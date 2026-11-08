"""
Road Divider, Central Median, Guardrail, and Barrier Detection Module.

Identifies:
- Central road medians separating opposing traffic
- Concrete road dividers (Jersey barriers)
- Metal guardrails and crash barriers
- Raised curbs and divider islands
- Geometric spatial placement (central, left-adjacent, right-adjacent)
- Clearance distance and corridor proximity
"""

import logging
from typing import Dict, List, Tuple, Optional, Any
import cv2
import numpy as np

import src.config as config
from src.models_manager import ModelManager

logger = logging.getLogger(__name__)


class RoadDividerDetector:
    """
    Perception engine for identifying road dividers, medians, guardrails, and barriers.
    Combines semantic segmentation classes (wall, fence) with spatial geometry and depth.
    """

    def __init__(
        self,
        model_manager: Optional[ModelManager] = None,
        model_name: str = config.SEGMENTATION_MODEL_NAME,
        device: Optional[str] = None
    ):
        """
        Initialize the RoadDividerDetector.

        Args:
            model_manager: Shared ModelManager instance.
            model_name: Segmentation checkpoint name.
            device: Inference device override.
        """
        self.model_name = model_name
        self.device = device

        if model_manager is None:
            self.manager = ModelManager(device=device)
        else:
            self.manager = model_manager

        self.model = self.manager.get_model(self.model_name)

    def detect_dividers(
        self,
        frame: np.ndarray,
        corridor_info: Optional[Dict[str, Any]] = None,
        depth_map: Optional[np.ndarray] = None,
        semantic_mask: Optional[np.ndarray] = None
    ) -> List[Dict[str, Any]]:
        """
        Detects road dividers, medians, guardrails, and barriers in the frame.

        Args:
            frame: OpenCV BGR NumPy image.
            corridor_info: Current active navigation corridor geometry.
            depth_map: Optional monocular depth map.
            semantic_mask: Precomputed semantic class map (avoids duplicate inference).

        Returns:
            List of detected divider dictionaries.
        """
        dividers: List[Dict[str, Any]] = []
        if frame is None or frame.size == 0:
            return dividers

        h, w = frame.shape[:2]

        # 1. Extract semantic masks for barrier/divider classes (Reuse if precomputed)
        if semantic_mask is not None:
            if semantic_mask.shape[:2] != (h, w):
                s_mask = cv2.resize(semantic_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            else:
                s_mask = semantic_mask
            wall_mask = np.where(s_mask == config.SEMANTIC_WALL_CLASS_ID, 255, 0).astype(np.uint8)
            fence_mask = np.where(s_mask == config.SEMANTIC_FENCE_CLASS_ID, 255, 0).astype(np.uint8)
        else:
            wall_mask, fence_mask = self._get_divider_masks(frame)

        # 2. Extract concrete divider candidates from wall_mask (Cityscapes class 3)
        if wall_mask is not None and np.count_nonzero(wall_mask) > 100:
            concrete_items = self._process_mask_regions(
                mask=wall_mask,
                divider_type=config.DIVIDER_TYPE_CONCRETE,
                default_label="Concrete Divider",
                frame_w=w,
                frame_h=h,
                corridor_info=corridor_info,
                depth_map=depth_map
            )
            dividers.extend(concrete_items)

        # 3. Extract guardrail candidates from fence_mask (Cityscapes class 4)
        if fence_mask is not None and np.count_nonzero(fence_mask) > 100:
            guardrail_items = self._process_mask_regions(
                mask=fence_mask,
                divider_type=config.DIVIDER_TYPE_GUARDRAIL,
                default_label="Metal Guardrail",
                frame_w=w,
                frame_h=h,
                corridor_info=corridor_info,
                depth_map=depth_map
            )
            dividers.extend(guardrail_items)

        # 4. Fallback / supplementary CV edge detector for raised curbs / central medians
        if not dividers:
            cv_dividers = self._fallback_edge_dividers(frame, corridor_info, depth_map)
            dividers.extend(cv_dividers)

        return dividers

    def _get_divider_masks(self, frame: np.ndarray) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Extracts wall (class 3) and fence (class 4) masks from YOLO26 semantic segmentation."""
        if self.model is None:
            return None, None

        h, w = frame.shape[:2]
        try:
            results = self.model.predict(
                source=frame,
                imgsz=config.DEFAULT_IMGSZ,
                verbose=False,
                device=self.manager.device
            )
            if not results or len(results) == 0:
                return None, None

            res = results[0]
            if not hasattr(res, "semantic_mask") or res.semantic_mask is None:
                return None, None

            mask_data = res.semantic_mask.data
            if mask_data is None:
                return None, None

            mask_np = mask_data.cpu().numpy().astype(np.uint8)
            if mask_np.shape[:2] != (h, w):
                mask_np = cv2.resize(mask_np, (w, h), interpolation=cv2.INTER_NEAREST)

            wall = np.where(mask_np == config.SEMANTIC_WALL_CLASS_ID, 255, 0).astype(np.uint8)
            fence = np.where(mask_np == config.SEMANTIC_FENCE_CLASS_ID, 255, 0).astype(np.uint8)
            return wall, fence

        except Exception as e:
            logger.debug(f"Divider semantic mask extraction error: {e}")
            return None, None

    def _process_mask_regions(
        self,
        mask: np.ndarray,
        divider_type: str,
        default_label: str,
        frame_w: int,
        frame_h: int,
        corridor_info: Optional[Dict[str, Any]],
        depth_map: Optional[np.ndarray]
    ) -> List[Dict[str, Any]]:
        """Converts binary segmentation blobs into structured divider objects."""
        items: List[Dict[str, Any]] = []

        # Find connected components / contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        min_area = (frame_w * frame_h) * 0.003  # Minimum 0.3% frame area

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area:
                continue

            x, y, bw, bh = cv2.boundingRect(cnt)
            # Filter out top sky or distant background structures
            if (y + bh) < (frame_h * 0.40):
                continue

            cx = x + (bw / 2.0)
            cy = y + (bh / 2.0)

            # Determine lateral position
            if cx < frame_w * 0.38:
                lat_pos = "LEFT"
                separates = False
                cur_type = divider_type
                label = default_label
            elif cx > frame_w * 0.62:
                lat_pos = "RIGHT"
                separates = False
                cur_type = divider_type
                label = default_label
            else:
                lat_pos = "CENTER"
                separates = True
                cur_type = config.DIVIDER_TYPE_MEDIAN
                label = "Central Road Median"

            # Check corridor overlap
            in_corridor = False
            if corridor_info:
                cx_min = corridor_info.get("x_min", int(frame_w * 0.30))
                cx_max = corridor_info.get("x_max", int(frame_w * 0.70))
                if not (x + bw < cx_min or x > cx_max):
                    in_corridor = True

            # Relative Proximity based on vertical position and screen occupancy
            area_ratio = float(bw * bh) / float(frame_w * frame_h)
            if area_ratio > config.PROXIMITY_MEDIUM_MAX or (y + bh) > frame_h * 0.85:
                prox = "NEAR"
            elif area_ratio > config.PROXIMITY_FAR_MAX or (y + bh) > frame_h * 0.65:
                prox = "MEDIUM"
            else:
                prox = "FAR"

            items.append({
                "type": cur_type,
                "label": label,
                "bbox": [x, y, x + bw, y + bh],
                "lateral_position": lat_pos,
                "separates_traffic": separates,
                "in_corridor": in_corridor,
                "proximity": prox,
                "width_px": bw,
                "confidence": 0.85,
                "contour": cnt
            })

        return items

    def _fallback_edge_dividers(
        self,
        frame: np.ndarray,
        corridor_info: Optional[Dict[str, Any]],
        depth_map: Optional[np.ndarray]
    ) -> List[Dict[str, Any]]:
        """
        Detects raised curbs or roadside safety barriers via vertical edge clustering.
        """
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        abs_sobel = np.uint8(np.absolute(sobel_x))
        _, edge_thresh = cv2.threshold(abs_sobel, 60, 255, cv2.THRESH_BINARY)

        # Region: bottom half sides
        side_mask = np.zeros((h, w), dtype=np.uint8)
        cv2.rectangle(side_mask, (0, int(h * 0.50)), (int(w * 0.20), h), 255, -1)
        cv2.rectangle(side_mask, (int(w * 0.80), int(h * 0.50)), (w, h), 255, -1)
        masked_edges = cv2.bitwise_and(edge_thresh, side_mask)

        items: List[Dict[str, Any]] = []
        contours, _ = cv2.findContours(masked_edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for cnt in contours:
            x, y, bw, bh = cv2.boundingRect(cnt)
            if bh > 40 and bw > 15:
                lat = "LEFT" if (x + bw / 2.0) < w / 2.0 else "RIGHT"
                items.append({
                    "type": config.DIVIDER_TYPE_CURB,
                    "label": "Raised Curb / Side Barrier",
                    "bbox": [x, y, x + bw, y + bh],
                    "lateral_position": lat,
                    "separates_traffic": False,
                    "in_corridor": False,
                    "proximity": "MEDIUM" if (y + bh) > h * 0.75 else "FAR",
                    "width_px": bw,
                    "confidence": 0.65,
                    "contour": cnt
                })
                break  # Pick strongest

        return items
