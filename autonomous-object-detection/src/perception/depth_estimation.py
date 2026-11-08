"""
Monocular Depth Estimation Module using YOLO26 Architecture.

Uses yolo26n-depth.pt to infer a dense pixel-aligned depth map and extract
robust object-level depth statistics (median / trimmed mean) within target bounding boxes.
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
import cv2
import numpy as np
import torch

import src.config as config
from src.models_manager import ModelManager

logger = logging.getLogger(__name__)


class DepthEstimator:
    """
    Monocular depth estimator powered by YOLO26 Depth model.
    """

    def __init__(
        self,
        model_name: str = config.DEPTH_MODEL_NAME,
        model_manager: Optional[ModelManager] = None,
        device: Optional[str] = None
    ):
        """
        Initialize the DepthEstimator.

        Args:
            model_name: Depth checkpoint ('yolo26n-depth.pt').
            model_manager: Shared ModelManager instance.
            device: Optional inference device override.
        """
        self.model_name = model_name
        if model_manager is None:
            self.manager = ModelManager(device=device)
        else:
            self.manager = model_manager

        self.model = self.manager.get_model(self.model_name)
        self.enabled = (self.model is not None)

        # Depth history mapping track_id -> depth values for trend estimation
        self.depth_history: Dict[int, List[float]] = {}

        if self.enabled:
            logger.info(f"DepthEstimator ready using '{self.model_name}'.")
        else:
            logger.warning(f"DepthEstimator could not load '{self.model_name}'. Depth disabled.")

    def estimate_depth(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """
        Infers dense depth map for the entire frame.

        Args:
            frame: OpenCV BGR NumPy frame.

        Returns:
            2D numpy array of shape (H, W) with relative depth values, or None if disabled.
        """
        if not self.enabled or self.model is None or frame is None or frame.size == 0:
            return None

        h, w = frame.shape[:2]

        try:
            results = self.model.predict(
                source=frame,
                imgsz=config.DEFAULT_IMGSZ,
                verbose=False,
                device=self.manager.device
            )

            if len(results) == 0:
                return None

            res = results[0]
            if not hasattr(res, "depth") or res.depth is None:
                return None

            depth_tensor = res.depth.data
            if isinstance(depth_tensor, torch.Tensor):
                depth_map = depth_tensor.cpu().numpy().astype(np.float32)
            else:
                depth_map = np.asarray(depth_tensor, dtype=np.float32)

            if depth_map.shape[:2] != (h, w):
                depth_map = cv2.resize(depth_map, (w, h), interpolation=cv2.INTER_LINEAR)

            return depth_map

        except Exception as e:
            logger.warning(f"Depth estimation inference error: {e}")
            return None

    def extract_object_depth(
        self,
        depth_map: Optional[np.ndarray],
        bbox: List[float],
        track_id: Optional[int] = None
    ) -> Tuple[Optional[float], str]:
        """
        Extracts robust object-level depth statistic within the inner ROI of a bounding box.

        Args:
            depth_map: 2D depth array (H, W).
            bbox: Bounding box [x1, y1, x2, y2].
            track_id: Optional track ID for temporal depth trend.

        Returns:
            Tuple of (estimated_relative_depth, depth_trend)
        """
        if depth_map is None:
            return None, "unavailable"

        h, w = depth_map.shape[:2]
        x1, y1, x2, y2 = [int(v) for v in bbox]

        # Use the inner 65% core region of the bbox to avoid background pixels
        bw = max(1, x2 - x1)
        bh = max(1, y2 - y1)
        pad_x = int(bw * 0.17)
        pad_y = int(bh * 0.17)

        roi_x1 = max(0, x1 + pad_x)
        roi_y1 = max(0, y1 + pad_y)
        roi_x2 = min(w, x2 - pad_x)
        roi_y2 = min(h, y2 - pad_y)

        if roi_x2 <= roi_x1 or roi_y2 <= roi_y1:
            return None, "unavailable"

        roi_depth = depth_map[roi_y1:roi_y2, roi_x1:roi_x2]
        if roi_depth.size == 0:
            return None, "unavailable"

        # Robust median depth
        median_val = float(np.median(roi_depth))

        # Depth trend calculation
        trend = "stable"
        if track_id is not None:
            if track_id not in self.depth_history:
                self.depth_history[track_id] = []
            self.depth_history[track_id].append(median_val)
            if len(self.depth_history[track_id]) > 6:
                self.depth_history[track_id].pop(0)

            history = self.depth_history[track_id]
            if len(history) >= 3:
                delta = history[-1] - history[0]
                if delta < -0.15:
                    trend = "approaching"
                elif delta > 0.15:
                    trend = "receding"

        return round(median_val, 2), trend

    def purge_tracks(self, expired_ids: Any) -> None:
        """Purges depth tracking records for terminated tracks to prevent memory accumulation."""
        if not expired_ids:
            return
        for tid in expired_ids:
            if tid in self.depth_history:
                del self.depth_history[tid]
