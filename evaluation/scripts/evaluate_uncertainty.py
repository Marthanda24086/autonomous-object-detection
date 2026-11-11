"""
Calibration and Expected Calibration Error (ECE) Evaluation for ForensiRoad.
Computes reliability diagrams, ECE, Brier score, and confidence error bins.
"""

import numpy as np
from typing import List, Dict, Any, Tuple

def compute_expected_calibration_error(
    confidences: List[float],
    correctness_binary: List[int],
    n_bins: int = 10
) -> Dict[str, Any]:
    """
    Computes Expected Calibration Error (ECE) and Maximum Calibration Error (MCE).
    
    Args:
        confidences: Predicted confidence scores in range [0.0, 1.0].
        correctness_binary: 1 if prediction was a True Positive (correct), 0 if False Positive.
        n_bins: Number of equal-width probability bins (default: 10).
        
    Returns:
        Dictionary with 'ece', 'mce', 'brier_score', and 'bin_data'.
    """
    if len(confidences) == 0:
        return {"ece": 0.0, "mce": 0.0, "brier_score": 0.0, "bin_data": []}

    confs = np.array(confidences)
    corrects = np.array(correctness_binary)
    bin_limits = np.linspace(0.0, 1.0, n_bins + 1)
    
    ece = 0.0
    mce = 0.0
    bin_data = []
    n_total = len(confs)

    for i in range(n_bins):
        bin_lower = bin_limits[i]
        bin_upper = bin_limits[i + 1]
        
        in_bin = (confs >= bin_lower) & (confs < bin_upper) if i < n_bins - 1 else (confs >= bin_lower) & (confs <= bin_upper)
        bin_count = int(np.sum(in_bin))

        if bin_count > 0:
            bin_acc = float(np.mean(corrects[in_bin]))
            bin_conf = float(np.mean(confs[in_bin]))
            abs_diff = abs(bin_acc - bin_conf)
            weight = bin_count / float(n_total)
            ece += weight * abs_diff
            mce = max(mce, abs_diff)

            bin_data.append({
                "bin_range": (round(bin_lower, 2), round(bin_upper, 2)),
                "count": bin_count,
                "accuracy": round(bin_acc, 4),
                "confidence": round(bin_conf, 4),
                "calibration_gap": round(abs_diff, 4)
            })

    brier_score = float(np.mean((confs - corrects) ** 2))

    return {
        "ece": round(float(ece), 4),
        "mce": round(float(mce), 4),
        "brier_score": round(float(brier_score), 4),
        "total_samples": n_total,
        "bin_data": bin_data
    }
