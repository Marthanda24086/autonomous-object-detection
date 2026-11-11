"""
Roadside Object and Peripheral Hazard Detection Module.

Distinguishes roadside objects (parked vehicles, utility poles, pedestrians on sidewalks,
guardrails, roadside barriers) from obstacles occupying the active driving corridor.
"""

from typing import Dict, List, Tuple, Optional, Any
import numpy as np

import src.config as config


class RoadsideDetector:
    """
    Perception engine that partitions detections into in-corridor driving obstacles
    versus peripheral roadside objects and infrastructure hazards.
    """

    def __init__(self):
        """Initialize RoadsideDetector."""
        pass

    def classify_roadside_objects(
        self,
        detections: List[Dict[str, Any]],
        drivable_mask: Optional[np.ndarray],
        corridor_info: Optional[Dict[str, Any]],
        frame_width: int,
        frame_height: int
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Classifies detections into active corridor obstacles vs roadside objects.

        Args:
            detections: List of detection dictionaries from YOLO26Detector.
            drivable_mask: Binary mask of drivable road surface.
            corridor_info: Active navigation corridor geometry.
            frame_width: Width of image frame.
            frame_height: Height of image frame.

        Returns:
            Tuple of:
            - corridor_obstacles: Objects actively occupying or impending the driving path.
            - roadside_objects: Peripheral objects located on sidewalks, shoulders, or roadside.
        """
        corridor_obstacles: List[Dict[str, Any]] = []
        roadside_objects: List[Dict[str, Any]] = []

        corr_x_min = corridor_info.get("x_min", int(frame_width * 0.30)) if corridor_info else int(frame_width * 0.30)
        corr_x_max = corridor_info.get("x_max", int(frame_width * 0.70)) if corridor_info else int(frame_width * 0.70)

        for det in detections:
            x1, y1, x2, y2 = [int(v) for v in det["bbox"]]
            cx = (x1 + x2) / 2.0
            cy = (y1 + y2) / 2.0
            cname = det["class_name"].lower()

            # Check if object center is inside the active corridor
            in_corr = det.get("in_corridor", False)
            if not in_corr:
                in_corr = (corr_x_min <= cx <= corr_x_max)

            # Check if object base is on the drivable road surface
            base_y = min(frame_height - 1, max(0, int(y2)))
            base_x = min(frame_width - 1, max(0, int(cx)))
            on_drivable_road = True
            if drivable_mask is not None:
                on_drivable_road = bool(drivable_mask[base_y, base_x] > 0)

            # Lateral clearance computation (pixels to ego corridor boundary)
            if cx < corr_x_min:
                lat_side = "LEFT_ROADSIDE"
                clearance_px = max(0.0, float(corr_x_min - x2))
                is_intruding = (x2 > corr_x_min)
            elif cx > corr_x_max:
                lat_side = "RIGHT_ROADSIDE"
                clearance_px = max(0.0, float(x1 - corr_x_max))
                is_intruding = (x1 < corr_x_max)
            else:
                lat_side = "IN_CORRIDOR"
                clearance_px = 0.0
                is_intruding = False

            # Inferred 6-tier location categorization
            if in_corr:
                location_category = "INSIDE_EGO_LANE"
            elif is_intruding:
                location_category = "INTRUDING_ACTIVE_LANE"
            elif on_drivable_road:
                location_category = "INSIDE_ADJACENT_LANE" if (abs(cx - frame_width * 0.50) < frame_width * 0.38) else "ON_ROAD_SHOULDER"
            else:
                location_category = "ROADSIDE" if cy > frame_height * 0.40 else "OUTSIDE_DRIVABLE_REGION"

            # Annotate detection record
            det["lateral_side"] = lat_side
            det["on_drivable_road"] = on_drivable_road
            det["lateral_clearance_px"] = round(clearance_px, 1)
            det["is_intruding"] = is_intruding
            det["location_category"] = location_category

            # Infrastructure and stationary objects outside corridor are roadside
            is_infrastructure = cname in ["traffic light", "stop sign", "fire hydrant", "pole"]
            is_outside = (not in_corr and not is_intruding) or not on_drivable_road

            if is_outside or is_infrastructure:
                det["is_roadside"] = True
                roadside_objects.append(det)
            else:
                det["is_roadside"] = False
                corridor_obstacles.append(det)

        return corridor_obstacles, roadside_objects
