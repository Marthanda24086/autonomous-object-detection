"""
Traffic Sign and Traffic Light State Recognition Module.

Provides fine-grained classification for traffic light states (RED, YELLOW, GREEN, UNKNOWN)
using HSV chromaticity and spatial positioning with temporal smoothing, as well as
handling traffic sign localizations.
"""

from typing import Dict, Any, List, Optional, Tuple
import cv2
import numpy as np
import src.config as config


class TrafficRecognizer:
    """
    Analyzes detected traffic lights and signs to determine signal states
    and infrastructure warnings.
    """

    def __init__(self, smoothing_window: int = 5):
        """
        Initialize the TrafficRecognizer.

        Args:
            smoothing_window: Number of frames to smooth traffic light states over.
        """
        self.smoothing_window = smoothing_window
        # Mapping track_id (or fallback position key) -> state history
        self.tl_history: Dict[str, List[str]] = {}

    # Minimum bbox size (pixels) required to attempt HSV analysis
    # Smaller crops produce too much noise on 4K and compressed video
    MIN_TL_WIDTH = 12
    MIN_TL_HEIGHT = 20

    def classify_traffic_light(
        self,
        frame: np.ndarray,
        bbox: List[float],
        track_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Classifies the active illuminated signal of a detected traffic light.

        Args:
            frame: OpenCV BGR frame.
            bbox: Traffic light bounding box [x1, y1, x2, y2].
            track_id: Optional tracking ID for temporal smoothing.

        Returns:
            Dictionary containing:
            - 'state': 'RED', 'YELLOW', 'GREEN', or 'UNKNOWN'
            - 'confidence': float
            - 'color_bgr': (B, G, R) tuple for display
        """
        _unknown = {"state": config.TL_COLOR_UNKNOWN, "confidence": 0.0, "color_bgr": (128, 128, 128)}

        if frame is None or frame.size == 0:
            return _unknown

        h, w = frame.shape[:2]
        x1, y1, x2, y2 = [int(v) for v in bbox]

        # Clamp to frame bounds
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)

        bbox_w = x2 - x1
        bbox_h = y2 - y1

        # Hard minimum: very small detections on 4K are too noisy for HSV
        if bbox_w < 4 or bbox_h < 8:
            return _unknown

        # Soft guard: skip HSV on tiny traffic light bboxes to avoid false positives
        # (common in 4K footage where distant lights are only a few pixels)
        if bbox_w < self.MIN_TL_WIDTH or bbox_h < self.MIN_TL_HEIGHT:
            return _unknown

        crop = frame[y1:y2, x1:x2]
        crop_h, crop_w = crop.shape[:2]

        # Convert to HSV color space
        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)

        # Color thresholds in HSV
        # Red wraps around 0/180
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([180, 255, 255])
        mask_red = cv2.bitwise_or(
            cv2.inRange(hsv, lower_red1, upper_red1),
            cv2.inRange(hsv, lower_red2, upper_red2)
        )

        # Yellow / Amber (H ~ 15-35)
        lower_yellow = np.array([15, 90, 110])
        upper_yellow = np.array([35, 255, 255])
        mask_yellow = cv2.inRange(hsv, lower_yellow, upper_yellow)

        # Green (H ~ 40-90)
        lower_green = np.array([40, 80, 100])
        upper_green = np.array([90, 255, 255])
        mask_green = cv2.inRange(hsv, lower_green, upper_green)

        # Calculate brightness and spatial positioning
        # Standard vertical traffic light: RED is at top, YELLOW in middle, GREEN at bottom
        top_slice = slice(0, int(crop_h * 0.45))
        mid_slice = slice(int(crop_h * 0.25), int(crop_h * 0.75))
        bottom_slice = slice(int(crop_h * 0.55), crop_h)

        red_score = float(np.count_nonzero(mask_red[top_slice, :])) * 1.5 + float(np.count_nonzero(mask_red))
        yellow_score = float(np.count_nonzero(mask_yellow[mid_slice, :])) * 1.5 + float(np.count_nonzero(mask_yellow))
        green_score = float(np.count_nonzero(mask_green[bottom_slice, :])) * 1.5 + float(np.count_nonzero(mask_green))

        total_pixels = float(crop_h * crop_w)
        scores = {
            config.TL_COLOR_RED: red_score,
            config.TL_COLOR_YELLOW: yellow_score,
            config.TL_COLOR_GREEN: green_score
        }

        best_color = max(scores, key=scores.get)
        best_score = scores[best_color]

        # Minimum pixel threshold to avoid false positives from noise
        if best_score < max(3.0, total_pixels * 0.02):
            raw_state = config.TL_COLOR_UNKNOWN
            confidence = 0.0
        else:
            raw_state = best_color
            confidence = min(0.95, best_score / max(1.0, total_pixels * 0.25))

        # Temporal smoothing
        history_key = str(track_id) if track_id is not None else f"{x1 // 20}_{y1 // 20}"
        if history_key not in self.tl_history:
            # Prevent unbounded memory accumulation over long video streams
            if len(self.tl_history) > 128:
                oldest_key = next(iter(self.tl_history))
                del self.tl_history[oldest_key]
            self.tl_history[history_key] = []
        
        self.tl_history[history_key].append(raw_state)
        if len(self.tl_history[history_key]) > self.smoothing_window:
            self.tl_history[history_key].pop(0)

        # Majority voting
        votes = self.tl_history[history_key]
        smoothed_state = max(set(votes), key=votes.count)

        color_map = {
            config.TL_COLOR_RED: (0, 0, 255),
            config.TL_COLOR_YELLOW: (0, 215, 255),
            config.TL_COLOR_GREEN: (0, 255, 0),
            config.TL_COLOR_UNKNOWN: (128, 128, 128)
        }

        return {
            "state": smoothed_state,
            "confidence": round(confidence, 2),
            "color_bgr": color_map.get(smoothed_state, (128, 128, 128))
        }

    def process_traffic_elements(
        self,
        frame: np.ndarray,
        detections: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Enhances detections with traffic light state and traffic sign properties.
        """
        for det in detections:
            cname = det["class_name"]
            if cname == "traffic light":
                tl_info = self.classify_traffic_light(
                    frame=frame,
                    bbox=det["bbox"],
                    track_id=det.get("track_id")
                )
                det["traffic_light_state"] = tl_info["state"]
                det["traffic_light_confidence"] = tl_info["confidence"]
            elif cname == "stop sign":
                det["traffic_sign_type"] = "STOP SIGN"

        return detections
