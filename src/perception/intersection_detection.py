"""
Side Road, Branching Road, T-Junction, and Cross-Intersection Detection Module.

Identifies:
- Left-side branching roads and merging lanes
- Right-side branching roads and exit ramps
- T-junctions and cross intersections
- Potential cross-traffic entry zones
- Lateral drivable area expansions beyond standard driving corridor
"""

import logging
from typing import Dict, List, Tuple, Optional, Any
import cv2
import numpy as np

import src.config as config

logger = logging.getLogger(__name__)


class IntersectionDetector:
    """
    Analyzes drivable road surface topology and lateral expansions to detect
    branching side roads, intersections, and junction merge regions.
    """

    def __init__(self, min_branch_width_ratio: float = 0.12):
        """
        Initialize the IntersectionDetector.

        Args:
            min_branch_width_ratio: Minimum lateral road expansion ratio to confirm a side road.
        """
        self.min_branch_width_ratio = min_branch_width_ratio
        self.history_intersections: List[Dict[str, Any]] = []

    def detect_intersections(
        self,
        frame: np.ndarray,
        drivable_mask: Optional[np.ndarray],
        corridor_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyzes road surface geometry to recognize intersections and side roads.

        Args:
            frame: OpenCV BGR NumPy image.
            drivable_mask: Binary uint8 mask of drivable road surface.
            corridor_info: Current active navigation corridor geometry.

        Returns:
            Dictionary containing:
            - 'detected': bool
            - 'intersection_type': config.INTERSECTION_TYPE_*
            - 'has_left_branch': bool
            - 'has_right_branch': bool
            - 'branch_polygons': List of np.ndarray polygon coordinates for branching roads
            - 'entry_zones': List of bounding boxes [x1, y1, x2, y2] for potential entering traffic
            - 'confidence': float
            - 'explanation': str
        """
        empty_res = {
            "detected": False,
            "intersection_type": config.INTERSECTION_TYPE_NONE,
            "has_left_branch": False,
            "has_right_branch": False,
            "branch_polygons": [],
            "entry_zones": [],
            "confidence": 0.0,
            "explanation": "No side roads or junctions detected. Linear driving path."
        }

        if frame is None or frame.size == 0 or drivable_mask is None:
            return empty_res

        h, w = frame.shape[:2]
        road_pixels = np.count_nonzero(drivable_mask)
        if road_pixels < (w * h * 0.05):
            return empty_res

        # 1. Measure lateral drivable span in mid-road horizon (40% to 75% height)
        y_top = int(h * 0.45)
        y_bottom = int(h * 0.75)
        mid_mask = drivable_mask[y_top:y_bottom, :]

        # Standard corridor horizontal bounds
        corr_x_min = corridor_info.get("x_min", int(w * 0.30)) if corridor_info else int(w * 0.30)
        corr_x_max = corridor_info.get("x_max", int(w * 0.70)) if corridor_info else int(w * 0.70)

        # 2. Check for Left-Side Branch (Drivable pixels significantly extending left of corridor)
        left_region = mid_mask[:, :corr_x_min]
        left_road_pixels = np.count_nonzero(left_region)
        left_threshold = (corr_x_min * (y_bottom - y_top)) * self.min_branch_width_ratio
        has_left = bool(left_road_pixels > left_threshold)

        # 3. Check for Right-Side Branch (Drivable pixels significantly extending right of corridor)
        right_region = mid_mask[:, corr_x_max:]
        right_road_pixels = np.count_nonzero(right_region)
        right_threshold = ((w - corr_x_max) * (y_bottom - y_top)) * self.min_branch_width_ratio
        has_right = bool(right_road_pixels > right_threshold)

        # 4. Classify Intersection Type
        branch_polygons = []
        entry_zones = []
        confidence = 0.0

        if has_left and has_right:
            itype = config.INTERSECTION_TYPE_CROSS
            confidence = 0.88
            explanation = "Cross-Intersection detected: Active left and right side road connections."
            # Left entry zone
            entry_zones.append([0, y_top, corr_x_min, y_bottom])
            # Right entry zone
            entry_zones.append([corr_x_max, y_top, w, y_bottom])

            poly_l = np.array([[0, y_bottom], [0, y_top], [corr_x_min, y_top], [corr_x_min, y_bottom]], dtype=np.int32)
            poly_r = np.array([[corr_x_max, y_bottom], [corr_x_max, y_top], [w, y_top], [w, y_bottom]], dtype=np.int32)
            branch_polygons.extend([poly_l, poly_r])

        elif has_left:
            itype = config.INTERSECTION_TYPE_LEFT_BRANCH
            confidence = 0.82
            explanation = "Left-Side Road detected: Potential merging or crossing traffic from left."
            entry_zones.append([0, y_top, corr_x_min, y_bottom])
            poly_l = np.array([[0, y_bottom], [0, y_top], [corr_x_min, y_top], [corr_x_min, y_bottom]], dtype=np.int32)
            branch_polygons.append(poly_l)

        elif has_right:
            itype = config.INTERSECTION_TYPE_RIGHT_BRANCH
            confidence = 0.82
            explanation = "Right-Side Road detected: Potential merging or exiting traffic on right."
            entry_zones.append([corr_x_max, y_top, w, y_bottom])
            poly_r = np.array([[corr_x_max, y_bottom], [corr_x_max, y_top], [w, y_top], [w, y_bottom]], dtype=np.int32)
            branch_polygons.append(poly_r)

        else:
            return empty_res

        return {
            "detected": True,
            "intersection_type": itype,
            "has_left_branch": has_left,
            "has_right_branch": has_right,
            "branch_polygons": branch_polygons,
            "entry_zones": entry_zones,
            "confidence": round(confidence, 2),
            "explanation": explanation
        }

    def is_vehicle_entering_from_side(
        self,
        vehicle_bbox: List[float],
        intersection_info: Dict[str, Any]
    ) -> bool:
        """
        Determines whether a vehicle detection is entering from an adjacent side-road.
        """
        if not intersection_info.get("detected"):
            return False

        vx1, vy1, vx2, vy2 = vehicle_bbox
        for ez in intersection_info.get("entry_zones", []):
            ex1, ey1, ex2, ey2 = ez
            # Check overlap between vehicle bounding box and entry zone
            ix1, iy1 = max(vx1, ex1), max(vy1, ey1)
            ix2, iy2 = min(vx2, ex2), min(vy2, ey2)
            if ix2 > ix1 and iy2 > iy1:
                overlap_area = (ix2 - ix1) * (iy2 - iy1)
                v_area = max(1.0, (vx2 - vx1) * (vy2 - vy1))
                if (overlap_area / v_area) > 0.35:
                    return True
        return False
