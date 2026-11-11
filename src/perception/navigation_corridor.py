"""
Adaptive Multi-Source Navigation Corridor and Obstacle Occupancy Analysis Module.

Dynamically constructs the vehicle's driving path corridor using:
1. Detected lane boundaries (primary)
2. Road boundaries and drivable-area polygon (secondary)
3. Road divider & median avoidance constraints (boundary clamping)
4. Geometric central corridor (tertiary fallback)

Evaluates 4-tier spatial occupancy:
- INSIDE_CORRIDOR
- PARTIALLY_OVERLAPPING
- ADJACENT_TO_CORRIDOR
- OUTSIDE_CORRIDOR
"""

from typing import Dict, List, Tuple, Any, Optional
import cv2
import numpy as np
import src.config as config


class NavigationCorridor:
    """
    Constructs multi-source adaptive driving path polygons and evaluates
    fine-grained obstacle/hazard corridor occupancy.
    """

    def __init__(
        self,
        x_min_ratio: float = config.CORRIDOR_X_MIN_RATIO,
        x_max_ratio: float = config.CORRIDOR_X_MAX_RATIO,
        y_min_ratio: float = config.CORRIDOR_Y_MIN_RATIO,
        y_max_ratio: float = config.CORRIDOR_Y_MAX_RATIO
    ):
        """
        Initialize the Navigation Corridor.

        Args:
            x_min_ratio, x_max_ratio, y_min_ratio, y_max_ratio: Normalized bounds for fallback corridor.
        """
        self.x_min_ratio = x_min_ratio
        self.x_max_ratio = x_max_ratio
        self.y_min_ratio = y_min_ratio
        self.y_max_ratio = y_max_ratio

    def construct_corridor(
        self,
        frame_width: int,
        frame_height: int,
        lane_info: Optional[Dict[str, Any]] = None,
        road_info: Optional[Dict[str, Any]] = None,
        dividers: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Builds the navigation corridor polygon fusing lanes, road boundaries, and divider constraints.

        Args:
            frame_width: Image width in pixels.
            frame_height: Image height in pixels.
            lane_info: Result dictionary from LaneDetector.
            road_info: Result dictionary from RoadDetector.
            dividers: List of detected road dividers/medians.

        Returns:
            Dictionary containing corridor polygon, source, bounds, and divider clearance.
        """
        source = "fallback_central"
        left_bound = []
        right_bound = []
        polygon = []

        # 1. Primary: Detected lane lines
        if lane_info and lane_info.get("valid") and len(lane_info.get("polygon", [])) >= 4:
            polygon = lane_info["polygon"]
            source = "adaptive_lanes"
            left_bound = lane_info.get("left_lane", [])
            right_bound = lane_info.get("right_lane", [])

        # 2. Secondary: Detected road boundaries & drivable polygon
        elif road_info and road_info.get("available") and road_info.get("drivable_polygon") is not None:
            poly_np = road_info["drivable_polygon"]
            if len(poly_np) >= 4:
                polygon = poly_np.tolist()
                source = "adaptive_road_boundaries"
                left_bound = road_info.get("left_boundary", [])
                right_bound = road_info.get("right_boundary", [])

        # 3. Tertiary: Geometric central corridor
        if not polygon or len(polygon) < 4:
            x1 = int(frame_width * self.x_min_ratio)
            x2 = int(frame_width * self.x_max_ratio)
            y1 = int(frame_height * self.y_min_ratio)
            y2 = int(frame_height * self.y_max_ratio)
            polygon = [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
            source = "fallback_central"
            left_bound = [[x1, y1], [x1, y2]]
            right_bound = [[x2, y1], [x2, y2]]

        # Calculate bounding horizontal limits
        poly_arr = np.array(polygon, dtype=np.int32)
        corr_x_min = int(np.min(poly_arr[:, 0]))
        corr_x_max = int(np.max(poly_arr[:, 0]))
        corr_y_min = int(np.min(poly_arr[:, 1]))
        corr_y_max = int(np.max(poly_arr[:, 1]))

        # Divider / Median Awareness (Constrain corridor away from active dividers)
        divider_clearance = True
        if dividers:
            for div in dividers:
                dx1, dy1, dx2, dy2 = div["bbox"]
                # If central median encroaches corridor, clamp bounds
                if div["separates_traffic"] and dx2 > corr_x_min and dx1 < corr_x_max:
                    divider_clearance = False
                    if div["lateral_position"] == "LEFT":
                        corr_x_min = max(corr_x_min, dx2 + 10)
                    elif div["lateral_position"] == "RIGHT":
                        corr_x_max = min(corr_x_max, dx1 - 10)

        # Compute adjacent lane corridors and shoulder regions
        lane_w = max(100.0, float(corr_x_max - corr_x_min))
        left_adj_poly = []
        right_adj_poly = []
        if left_bound and len(left_bound) >= 2:
            left_adj_poly = [
                [max(0, int(pt[0] - lane_w)), pt[1]] for pt in left_bound
            ] + list(reversed(left_bound))
        if right_bound and len(right_bound) >= 2:
            right_adj_poly = right_bound + [
                [min(frame_width - 1, int(pt[0] + lane_w)), pt[1]] for pt in reversed(right_bound)
            ]

        drivable_poly = road_info.get("drivable_polygon") if road_info else None
        if hasattr(drivable_poly, "tolist"):
            drivable_poly = drivable_poly.tolist()

        return {
            "polygon": polygon,
            "corridor_polygon": polygon,
            "ego_lane_polygon": polygon,
            "drivable_polygon": drivable_poly or polygon,
            "left_adjacent_polygon": left_adj_poly,
            "right_adjacent_polygon": right_adj_poly,
            "source": source,
            "left_boundary": left_bound,
            "right_boundary": right_bound,
            "x_min": corr_x_min,
            "x_max": corr_x_max,
            "y_min": corr_y_min,
            "y_max": corr_y_max,
            "divider_clearance": divider_clearance
        }

    def check_obstacle_occupancy(
        self,
        bbox: List[float],
        corridor_info: Dict[str, Any],
        frame_width: int,
        frame_height: int
    ) -> Tuple[bool, float]:
        """
        Determines whether a detected object bounding box intersects the driving corridor.

        Returns:
            Tuple of (in_corridor: bool, overlap_fraction: float)
        """
        poly_pts = corridor_info.get("polygon", [])
        if len(poly_pts) < 3:
            return False, 0.0

        x1, y1, x2, y2 = [int(v) for v in bbox]
        obj_w = max(1, x2 - x1)
        obj_h = max(1, y2 - y1)
        obj_area = float(obj_w * obj_h)

        # Method 1: Check ground contact point (bottom-center)
        contact_x = int((x1 + x2) / 2.0)
        contact_y = int(y2)

        poly_np = np.array(poly_pts, dtype=np.int32)
        inside_contact = cv2.pointPolygonTest(poly_np, (contact_x, contact_y), False) >= 0

        # Method 2: Polygon mask intersection test
        mask_corridor = np.zeros((frame_height, frame_width), dtype=np.uint8)
        cv2.fillPoly(mask_corridor, [poly_np], 255)

        mask_obj = np.zeros((frame_height, frame_width), dtype=np.uint8)
        cv2.rectangle(mask_obj, (x1, y1), (x2, y2), 255, -1)

        intersection = cv2.bitwise_and(mask_corridor, mask_obj)
        inter_area = float(np.count_nonzero(intersection))
        overlap_fraction = round(inter_area / max(1.0, obj_area), 3)

        in_corridor = inside_contact or (overlap_fraction > 0.15)
        return in_corridor, overlap_fraction

    def get_detailed_occupancy(
        self,
        bbox: List[float],
        corridor_info: Dict[str, Any],
        frame_width: int,
        frame_height: int
    ) -> str:
        """
        Returns one of 4 detailed spatial classifications:
        'INSIDE_CORRIDOR', 'PARTIALLY_OVERLAPPING', 'ADJACENT_TO_CORRIDOR', or 'OUTSIDE_CORRIDOR'.
        """
        in_corr, frac = self.check_obstacle_occupancy(bbox, corridor_info, frame_width, frame_height)
        if in_corr and frac >= 0.50:
            return "INSIDE_CORRIDOR"
        elif in_corr or frac > 0.10:
            return "PARTIALLY_OVERLAPPING"

        # Check adjacency (within 50px of corridor bounds)
        x1, _, x2, _ = bbox
        corr_x_min = corridor_info.get("x_min", int(frame_width * 0.30))
        corr_x_max = corridor_info.get("x_max", int(frame_width * 0.70))
        if abs(x2 - corr_x_min) < 50 or abs(x1 - corr_x_max) < 50:
            return "ADJACENT_TO_CORRIDOR"

        return "OUTSIDE_CORRIDOR"
