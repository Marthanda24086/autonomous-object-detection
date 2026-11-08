"""
Relative Proximity Estimation Module.

Combines 2D bounding-box area ratio geometry and monocular relative depth statistics
with temporal smoothing to classify objects into FAR, MEDIUM, and NEAR proximity categories.
"""

from typing import Dict, List, Tuple, Any, Optional
import src.config as config


class ProximityEstimator:
    """
    Evaluates relative proximity using screen occupancy and dense depth statistics.
    """

    def __init__(
        self,
        far_max: float = config.PROXIMITY_FAR_MAX,
        medium_max: float = config.PROXIMITY_MEDIUM_MAX,
        smoothing_window: int = 5
    ):
        """
        Initialize the ProximityEstimator.

        Args:
            far_max: Upper area ratio threshold for FAR classification.
            medium_max: Upper area ratio threshold for MEDIUM classification.
            smoothing_window: Temporal window for smoothing proximity transitions.
        """
        self.far_max = far_max
        self.medium_max = medium_max
        self.smoothing_window = smoothing_window
        # History mapping track_id -> list of raw proximity levels
        self.history: Dict[int, List[str]] = {}

    def estimate_proximity(
        self,
        bbox: List[float],
        frame_width: int,
        frame_height: int,
        depth_val: Optional[float] = None,
        track_id: Optional[int] = None
    ) -> Tuple[str, float]:
        """
        Calculates relative proximity for an individual detected object.

        TECHNICAL HONESTY NOTE:
        This is a relative proximity heuristic derived from 2D screen occupancy
        and relative monocular depth maps. It does not replace calibrated 3D LiDAR/stereo range sensors.

        Args:
            bbox: Bounding box [x1, y1, x2, y2].
            frame_width: Frame width in pixels.
            frame_height: Frame height in pixels.
            depth_val: Optional relative depth value from DepthEstimator.
            track_id: Optional tracking ID for temporal smoothing.

        Returns:
            Tuple of (proximity_level, area_ratio) where proximity_level is 'FAR', 'MEDIUM', or 'NEAR'.
        """
        if frame_width <= 0 or frame_height <= 0:
            return "FAR", 0.0

        x1, y1, x2, y2 = bbox
        bw = max(0.0, x2 - x1)
        bh = max(0.0, y2 - y1)
        bbox_area = bw * bh
        frame_area = float(frame_width * frame_height)
        area_ratio = bbox_area / frame_area

        # 1. Base classification from 2D geometry area ratio
        if area_ratio <= self.far_max:
            raw_prox = "FAR"
        elif area_ratio <= self.medium_max:
            raw_prox = "MEDIUM"
        else:
            raw_prox = "NEAR"

        # 2. Refine with depth estimation when available
        # Note: If relative depth is very small (< 1.5), promote to NEAR
        if depth_val is not None:
            if depth_val < 1.2:
                raw_prox = "NEAR"
            elif depth_val < 3.0 and raw_prox == "FAR":
                raw_prox = "MEDIUM"

        # 3. Apply temporal smoothing if track ID is present
        final_prox = raw_prox
        if track_id is not None:
            if track_id not in self.history:
                self.history[track_id] = []
            self.history[track_id].append(raw_prox)
            if len(self.history[track_id]) > self.smoothing_window:
                self.history[track_id].pop(0)

            # Majority voting over smoothing window
            votes = self.history[track_id]
            # Prioritize conservative safety: if NEAR appears in >= 40% of window, choose NEAR
            near_cnt = votes.count("NEAR")
            med_cnt = votes.count("MEDIUM")
            if near_cnt / len(votes) >= 0.40:
                final_prox = "NEAR"
            elif (near_cnt + med_cnt) / len(votes) >= 0.50:
                final_prox = "MEDIUM"
            else:
                final_prox = "FAR"

        return final_prox, round(area_ratio, 4)
