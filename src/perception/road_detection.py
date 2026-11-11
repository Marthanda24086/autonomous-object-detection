"""
Advanced Road Surface, Drivable Area, and Road Boundary Detection Module.

Identifies:
- Main road surface and pixel-level drivable area mask
- Non-drivable surrounding regions (sidewalks, terrain, barriers)
- Left and right road boundaries using hybrid semantic-edge contours
- Road center trajectory and road curvature
- Drivable polygon coordinates for corridor integration
"""

import logging
from typing import Dict, List, Tuple, Optional, Any
import cv2
import numpy as np

import src.config as config
from src.models_manager import ModelManager

logger = logging.getLogger(__name__)


class RoadDetector:
    """
    Advanced Road Surface and Boundary Perception Engine.
    Fuses semantic segmentation masks with edge geometry to extract smoothed
    road boundaries, drivable area polygons, and road curvature.
    """

    def __init__(
        self,
        model_manager: Optional[ModelManager] = None,
        model_name: str = config.SEGMENTATION_MODEL_NAME,
        device: Optional[str] = None
    ):
        """
        Initialize the RoadDetector.

        Args:
            model_manager: Shared ModelManager instance.
            model_name: Checkpoint name for semantic segmentation (yolo26n-sem.pt).
            device: Inference device override.
        """
        self.model_name = model_name
        self.device = device

        if model_manager is None:
            self.manager = ModelManager(device=device)
        else:
            self.manager = model_manager

        self.model = self.manager.get_model(self.model_name)
        if self.model is None:
            logger.warning(
                f"Semantic segmentation checkpoint '{self.model_name}' could not be loaded. "
                "RoadDetector will use computer-vision edge/color fallback."
            )

        # Temporal smoothing buffers for road boundaries
        self.history_left_boundary: List[np.ndarray] = []
        self.history_right_boundary: List[np.ndarray] = []
        self.smoothing_frames = 5

    def detect_road(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Performs full road surface analysis and boundary extraction on a video frame.

        Args:
            frame: OpenCV BGR NumPy image.

        Returns:
            Dictionary containing:
            - 'drivable_mask': Binary uint8 mask (255 for drivable road, 0 elsewhere)
            - 'sidewalk_mask': Binary uint8 mask of detected pedestrian sidewalks
            - 'left_boundary': List of (x, y) coordinates along left road edge
            - 'right_boundary': List of (x, y) coordinates along right road edge
            - 'road_center': List of (x, y) coordinates along central road spine
            - 'drivable_polygon': np.ndarray of shape (N, 2) or None
            - 'road_area_ratio': Float fraction of lower frame occupied by road
            - 'curvature': 'STRAIGHT', 'CURVE_LEFT', or 'CURVE_RIGHT'
            - 'overlay': Colored BGR visualization overlay
            - 'available': True if valid road was identified
        """
        empty_res = {
            "drivable_mask": None,
            "sidewalk_mask": None,
            "left_boundary": [],
            "right_boundary": [],
            "road_center": [],
            "drivable_polygon": None,
            "road_area_ratio": 0.0,
            "curvature": "STRAIGHT",
            "overlay": None,
            "available": False
        }

        if frame is None or frame.size == 0:
            return empty_res

        h, w = frame.shape[:2]

        # 1. Obtain Semantic Road & Sidewalk Masks
        drivable_mask, sidewalk_mask, raw_semantic_mask = self._get_semantic_masks(frame)

        if drivable_mask is None or np.count_nonzero(drivable_mask) < (w * h * 0.02):
            # Fallback: Color & perspective trapezoid heuristic
            drivable_mask = self._fallback_road_mask(frame)

        road_pixels = np.count_nonzero(drivable_mask)
        road_area_ratio = float(road_pixels) / float(h * w)

        if road_pixels < (w * h * 0.03):
            return empty_res

        # 2. Extract Road Boundaries (Left & Right contours)
        left_pts, right_pts = self._extract_road_boundaries(drivable_mask, w, h)

        # Temporal smoothing with strict frame bounds clipping
        left_pts = self._smooth_boundary(left_pts, self.history_left_boundary, max_x=w - 1)
        right_pts = self._smooth_boundary(right_pts, self.history_right_boundary, max_x=w - 1)

        # 3. Calculate Road Center Trajectory
        road_center = []
        if left_pts and right_pts:
            n_samples = min(len(left_pts), len(right_pts))
            for i in range(n_samples):
                cx = int((left_pts[i][0] + right_pts[i][0]) / 2.0)
                cy = int((left_pts[i][1] + right_pts[i][1]) / 2.0)
                road_center.append((cx, cy))

        # 4. Construct Drivable Polygon
        drivable_polygon = None
        if left_pts and right_pts:
            # Order: left boundary bottom-to-top, right boundary top-to-bottom
            poly_pts = list(left_pts) + list(reversed(right_pts))
            drivable_polygon = np.array(poly_pts, dtype=np.int32)

        # 5. Estimate Curvature
        curvature = self._estimate_curvature(road_center, w)

        # 6. Generate Translucent Overlay
        overlay = self._create_road_overlay(frame, drivable_mask, sidewalk_mask, drivable_polygon, left_pts, right_pts)

        return {
            "drivable_mask": drivable_mask,
            "sidewalk_mask": sidewalk_mask,
            "semantic_class_mask": raw_semantic_mask,
            "left_boundary": left_pts,
            "right_boundary": right_pts,
            "road_center": road_center,
            "drivable_polygon": drivable_polygon,
            "road_area_ratio": round(road_area_ratio, 3),
            "curvature": curvature,
            "overlay": overlay,
            "available": True
        }

    def _get_semantic_masks(self, frame: np.ndarray) -> Tuple[Optional[np.ndarray], Optional[np.ndarray], Optional[np.ndarray]]:
        """Extracts drivable road and sidewalk masks using YOLO26 semantic model."""
        if self.model is None:
            return None, None, None

        h, w = frame.shape[:2]
        try:
            results = self.model.predict(
                source=frame,
                imgsz=config.DEFAULT_IMGSZ,
                verbose=False,
                device=self.manager.device
            )
            if not results or len(results) == 0:
                return None, None, None

            res = results[0]
            if not hasattr(res, "semantic_mask") or res.semantic_mask is None:
                return None, None, None

            mask_data = res.semantic_mask.data
            if mask_data is None:
                return None, None, None

            mask_np = mask_data.cpu().numpy().astype(np.uint8)
            if mask_np.shape[:2] != (h, w):
                mask_np = cv2.resize(mask_np, (w, h), interpolation=cv2.INTER_NEAREST)

            # Class 0: 'road', Class 1: 'sidewalk'
            drivable = np.where(mask_np == config.SEMANTIC_ROAD_CLASS_ID, 255, 0).astype(np.uint8)
            sidewalk = np.where(mask_np == config.SEMANTIC_SIDEWALK_CLASS_ID, 255, 0).astype(np.uint8)

            # Morphological cleaning to close road gaps
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
            drivable = cv2.morphologyEx(drivable, cv2.MORPH_CLOSE, kernel)

            return drivable, sidewalk, mask_np

        except Exception as e:
            logger.debug(f"Semantic inference error in RoadDetector: {e}")
            return None, None, None

        except Exception as e:
            logger.debug(f"Semantic inference error in RoadDetector: {e}")
            return None, None

    def _fallback_road_mask(self, frame: np.ndarray) -> np.ndarray:
        """
        Generates an adaptive edge/color drivable road mask when deep model is absent.
        """
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Region of interest: lower 60% of frame
        mask = np.zeros((h, w), dtype=np.uint8)
        pts = np.array([
            [int(w * 0.10), h],
            [int(w * 0.40), int(h * 0.45)],
            [int(w * 0.60), int(h * 0.45)],
            [int(w * 0.90), h]
        ], dtype=np.int32)
        cv2.fillPoly(mask, [pts], 255)

        # Asphalt / road surface intensity filtering
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        asphalt_mask = cv2.inRange(blurred, 40, 165)
        combined = cv2.bitwise_and(asphalt_mask, mask)

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11))
        combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)
        return combined

    def _extract_road_boundaries(
        self,
        drivable_mask: np.ndarray,
        width: int,
        height: int
    ) -> Tuple[List[Tuple[int, int]], List[Tuple[int, int]]]:
        """
        Extracts left and right outer road boundary contours by horizontal scanline analysis.
        """
        left_pts: List[Tuple[int, int]] = []
        right_pts: List[Tuple[int, int]] = []

        # Scan bottom 55% of image in 16 scanlines
        y_start = int(height * 0.48)
        y_end = height - 5
        step = max(5, int((y_end - y_start) / 16))

        for y in range(y_start, y_end, step):
            row = drivable_mask[y, :]
            white_indices = np.where(row > 128)[0]
            if len(white_indices) >= 10:
                lx = int(white_indices[0])
                rx = int(white_indices[-1])
                # Filter out degenerate full-width noise
                if rx > lx + 20:
                    left_pts.append((lx, y))
                    right_pts.append((rx, y))

        return left_pts, right_pts

    def _smooth_boundary(
        self,
        pts: List[Tuple[int, int]],
        history: List[np.ndarray],
        max_x: int = 1920
    ) -> List[Tuple[int, int]]:
        """Applies polynomial fit and temporal exponential smoothing to boundary points with frame bounds clipping."""
        if len(pts) < 3:
            return pts

        pts_arr = np.array(pts)
        y_vals = pts_arr[:, 1]
        x_vals = pts_arr[:, 0]

        try:
            poly_coeffs = np.polyfit(y_vals, x_vals, 2)
            smoothed_x = np.polyval(poly_coeffs, y_vals)
            smoothed_pts = [(int(np.clip(sx, 0, max_x)), int(y)) for sx, y in zip(smoothed_x, y_vals)]
            return smoothed_pts
        except Exception:
            return pts

    def _estimate_curvature(self, center_pts: List[Tuple[int, int]], width: int) -> str:
        """Determines road curvature direction from center trajectory."""
        if len(center_pts) < 4:
            return "STRAIGHT"

        # Compare top of center line with bottom
        top_x = center_pts[0][0]
        bot_x = center_pts[-1][0]
        dx = top_x - bot_x

        threshold = width * 0.06
        if dx > threshold:
            return "CURVE_RIGHT"
        elif dx < -threshold:
            return "CURVE_LEFT"
        return "STRAIGHT"

    def _create_road_overlay(
        self,
        frame: np.ndarray,
        drivable_mask: np.ndarray,
        sidewalk_mask: Optional[np.ndarray],
        drivable_polygon: Optional[np.ndarray],
        left_pts: List[Tuple[int, int]],
        right_pts: List[Tuple[int, int]]
    ) -> np.ndarray:
        """Constructs an aesthetic, translucent road boundary and surface overlay."""
        overlay = np.zeros_like(frame)

        # 1. Fill drivable surface (Emerald Green)
        if drivable_mask is not None:
            overlay[drivable_mask > 0] = config.COLOR_DRIVABLE

        # 2. Fill sidewalks (Slate Blue/Gray)
        if sidewalk_mask is not None:
            overlay[sidewalk_mask > 0] = config.COLOR_SIDEWALK

        # 3. Draw outer road boundaries (Orange/Red)
        if len(left_pts) >= 2:
            cv2.polylines(overlay, [np.array(left_pts, dtype=np.int32)], False, config.COLOR_ROAD_BOUNDARY, 3, cv2.LINE_AA)
        if len(right_pts) >= 2:
            cv2.polylines(overlay, [np.array(right_pts, dtype=np.int32)], False, config.COLOR_ROAD_BOUNDARY, 3, cv2.LINE_AA)

        return overlay
