"""
Road Surface and Drivable-Area Semantic Segmentation Module.

Uses YOLO26 semantic segmentation architecture (yolo26n-sem.pt) to distinguish
drivable road surfaces and sidewalks from non-drivable surroundings.
"""

import logging
from typing import Dict, Any, Optional, Tuple
import cv2
import numpy as np
import torch

import src.config as config
from src.models_manager import ModelManager

logger = logging.getLogger(__name__)


class RoadSegmenter:
    """
    Performs semantic road surface and drivable area segmentation using YOLO26.
    """

    def __init__(
        self,
        model_name: str = config.SEGMENTATION_MODEL_NAME,
        model_manager: Optional[ModelManager] = None,
        device: Optional[str] = None
    ):
        """
        Initialize the RoadSegmenter.

        Args:
            model_name: Semantic segmentation checkpoint ('yolo26n-sem.pt').
            model_manager: Shared ModelManager instance.
            device: Optional inference device override.
        """
        self.model_name = model_name
        if model_manager is None:
            self.manager = ModelManager(device=device)
        else:
            self.manager = model_manager

        self.model = self.manager.get_model(self.model_name)
        self.class_names = getattr(self.model, "names", {}) if self.model else {}
        self.enabled = (self.model is not None)

        if self.enabled:
            logger.info(f"RoadSegmenter ready using '{self.model_name}' ({len(self.class_names)} classes).")
        else:
            logger.warning(f"RoadSegmenter could not load '{self.model_name}'. Segmentation disabled.")

    def segment(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Performs semantic segmentation on an image frame to identify drivable road and sidewalk.

        Args:
            frame: OpenCV BGR NumPy image.

        Returns:
            Dictionary containing:
            - 'available': bool
            - 'road_mask': np.ndarray of shape (H, W) (uint8 binary: 255 for road, 0 elsewhere)
            - 'sidewalk_mask': np.ndarray of shape (H, W) (uint8 binary)
            - 'road_ratio': float (fraction of image area covered by road)
            - 'overlay': np.ndarray with blended transparent colored masks
        """
        if not self.enabled or self.model is None or frame is None or frame.size == 0:
            return self._empty_result(frame)

        h, w = frame.shape[:2]

        try:
            results = self.model.predict(
                source=frame,
                imgsz=config.DEFAULT_IMGSZ,
                verbose=False,
                device=self.manager.device
            )

            if len(results) == 0:
                return self._empty_result(frame)

            res = results[0]

            # YOLO26 Semantic produces semantic_mask of shape (H, W) with class IDs
            if not hasattr(res, "semantic_mask") or res.semantic_mask is None:
                return self._empty_result(frame)

            # Extract raw mask tensor
            mask_data = res.semantic_mask.data
            if isinstance(mask_data, torch.Tensor):
                mask_np = mask_data.cpu().numpy().astype(np.int32)
            else:
                mask_np = np.asarray(mask_data, dtype=np.int32)

            # Ensure mask dimensions match the frame
            if mask_np.shape[:2] != (h, w):
                mask_np = cv2.resize(mask_np, (w, h), interpolation=cv2.INTER_NEAREST)

            # Identify road (class 0) and sidewalk (class 1)
            road_mask = np.uint8((mask_np == config.SEMANTIC_ROAD_CLASS_ID) * 255)
            sidewalk_mask = np.uint8((mask_np == config.SEMANTIC_SIDEWALK_CLASS_ID) * 255)

            total_px = float(h * w)
            road_px = float(np.count_nonzero(road_mask))
            road_ratio = round(road_px / max(1.0, total_px), 4)

            # Build visual overlay
            overlay = np.zeros_like(frame)
            overlay[road_mask > 0] = config.COLOR_DRIVABLE
            overlay[sidewalk_mask > 0] = config.COLOR_SIDEWALK

            return {
                "available": True,
                "road_mask": road_mask,
                "sidewalk_mask": sidewalk_mask,
                "road_ratio": road_ratio,
                "overlay": overlay
            }

        except Exception as e:
            logger.warning(f"Error during road semantic segmentation: {e}")
            return self._empty_result(frame)

    def _empty_result(self, frame: Optional[np.ndarray]) -> Dict[str, Any]:
        h, w = (frame.shape[:2]) if frame is not None else (480, 640)
        return {
            "available": False,
            "road_mask": np.zeros((h, w), dtype=np.uint8),
            "sidewalk_mask": np.zeros((h, w), dtype=np.uint8),
            "road_ratio": 0.0,
            "overlay": np.zeros((h, w, 3), dtype=np.uint8) if frame is not None else None
        }
