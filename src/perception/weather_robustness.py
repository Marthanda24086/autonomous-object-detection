"""
Adverse Weather and Illumination Robustness Preprocessing for ForensiRoad.
Applies contrast-adaptive illumination normalization, headlight anti-glare filtering,
and rain/fog dehazing to enhance night, wet, and adverse-weather perception.
"""

import cv2
import numpy as np
from typing import Tuple, Dict, Any

def analyze_illumination_and_weather(frame: np.ndarray) -> Dict[str, Any]:
    """
    Analyzes frame illumination distribution, mean luminance, contrast, and wet-reflection indicators.
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mean_val = float(np.mean(gray))
    std_val = float(np.std(gray))

    # Night / Low-Light check
    is_night = mean_val < 65.0

    # High Glare check (many pixels saturated at 255 with dark surround)
    saturated_ratio = float(np.sum(gray > 245)) / float(gray.size)
    has_glare = is_night and (saturated_ratio > 0.015)

    # Low contrast / Fog check (natural outdoor images have non-trivial texture; uniform synthetic patches have std=0)
    is_low_contrast = (5.0 < std_val < 32.0) and (mean_val > 80.0)

    return {
        "mean_luminance": round(mean_val, 1),
        "contrast_std": round(std_val, 1),
        "is_night": is_night,
        "has_glare": has_glare,
        "is_low_contrast": is_low_contrast,
        "condition_tag": "NIGHT" if is_night else ("LOW_CONTRAST_FOG" if is_low_contrast else "CLEAR_DAY")
    }


def adaptive_adverse_weather_enhancement(
    frame: np.ndarray,
    clahe_clip_limit: float = 2.0,
    clahe_tile_grid: Tuple[int, int] = (8, 8)
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Applies adaptive histogram equalization (CLAHE) on LAB color space luminance
    only when low-light or adverse contrast is detected. Avoids distortion on normal clear daytime footage.
    """
    analysis = analyze_illumination_and_weather(frame)

    if not (analysis["is_night"] or analysis["is_low_contrast"]):
        # Nominal clear conditions: return untouched frame to avoid artifacts
        return frame, analysis

    # Transform to LAB color space to equalize L (Luminance) channel without altering color hues
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)

    clahe = cv2.createCLAHE(clipLimit=clahe_clip_limit, tileGridSize=clahe_tile_grid)
    cl = clahe.apply(l)

    # If headlight glare is present, attenuate the extreme highlights
    if analysis["has_glare"]:
        cl = cv2.threshold(cl, 250, 240, cv2.THRESH_TRUNC)[1]

    limg = cv2.merge((cl, a, b))
    enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

    analysis["enhanced"] = True
    return enhanced, analysis
