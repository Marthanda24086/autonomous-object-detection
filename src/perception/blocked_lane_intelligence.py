"""
Blocked-Lane and Road Obstruction Intelligence Module for ForensiRoad.
Implements spatial lane occupancy using ground-contact footprints,
stationary vs moving vehicle differentiation, partial/full lane blockage classification,
available lateral clearance measurement, and alternative corridor availability assessment.
"""

from typing import List, Dict, Tuple, Optional, Any
import numpy as np
import cv2

from src.perception.data_contract import BlockedLaneEvent, Detection, LaneGeometry


class BlockedLaneIntelligence:
    """
    Evaluates spatial lane blockage and corridor availability without conflating
    mere object visibility with road obstruction.
    """

    def __init__(
        self,
        stationary_speed_threshold_px: float = 2.0,
        min_stationary_frames: int = 5,
        full_blockage_occupancy_ratio: float = 0.50,
        partial_blockage_occupancy_ratio: float = 0.15
    ):
        self.stationary_speed_threshold_px = stationary_speed_threshold_px
        self.min_stationary_frames = min_stationary_frames
        self.full_blockage_occupancy_ratio = full_blockage_occupancy_ratio
        self.partial_blockage_occupancy_ratio = partial_blockage_occupancy_ratio

    def evaluate_lane_blockage(
        self,
        detections: List[Dict[str, Any]],
        ego_corridor_polygon: Optional[np.ndarray],
        frame_width: int,
        frame_height: int,
        left_adjacent_polygon: Optional[np.ndarray] = None,
        right_adjacent_polygon: Optional[np.ndarray] = None,
        road_damages: Optional[List[Dict[str, Any]]] = None
    ) -> BlockedLaneEvent:
        """
        Evaluates whether the ego lane is clear, partially obstructed, or fully blocked.
        """
        if ego_corridor_polygon is None or len(ego_corridor_polygon) < 3:
            # Fallback geometric corridor if explicit polygon not provided
            poly_pts = np.array([
                [int(frame_width * 0.32), frame_height],
                [int(frame_width * 0.44), int(frame_height * 0.55)],
                [int(frame_width * 0.56), int(frame_height * 0.55)],
                [int(frame_width * 0.68), frame_height]
            ], dtype=np.int32)
            ego_corridor_polygon = poly_pts
        else:
            ego_corridor_polygon = np.array(ego_corridor_polygon, dtype=np.int32)

        blocking_ids: List[str] = []
        blocking_classes: List[str] = []
        surface_hazards: List[str] = []
        max_occupancy_ratio = 0.0
        ego_bottom_width = float(frame_width * 0.36)

        # 1. Evaluate Obstacles in Ego Lane via Ground-Contact Footprints
        for det in detections:
            bbox = det.get("bbox", [0, 0, 0, 0])
            x1, y1, x2, y2 = bbox
            bw = max(1.0, x2 - x1)
            bh = max(1.0, y2 - y1)

            # Ground-contact point (bottom center of bounding box)
            gx = (x1 + x2) / 2.0
            gy = float(y2)

            # Check point-in-polygon for ego corridor
            dist = cv2.pointPolygonTest(ego_corridor_polygon, (gx, gy), False)
            in_ego = dist >= 0

            # Also check if lower portion of bounding box significantly intersects corridor
            if not in_ego:
                # Test corners of bottom edge
                c1 = cv2.pointPolygonTest(ego_corridor_polygon, (x1, y2), False) >= 0
                c2 = cv2.pointPolygonTest(ego_corridor_polygon, (x2, y2), False) >= 0
                if c1 or c2:
                    in_ego = True

            if in_ego:
                det["lane_assignment"] = "EGO_LANE"
                cname = det.get("class_name", "object").lower()
                track_id = str(det.get("track_id", det.get("object_id", "obs")))
                motion = det.get("motion", "stationary")
                prox = det.get("proximity", "FAR")

                # Compute local lane width at scanline y2
                norm_y = max(0.0, min(1.0, (gy - frame_height * 0.50) / max(1.0, frame_height * 0.50)))
                local_lane_w = max(80.0, ego_bottom_width * (0.35 + 0.65 * norm_y))
                occ_ratio = min(1.0, float(bw) / local_lane_w)

                # Differentiate lead vehicles from stationary blockages:
                # A vehicle ahead at FAR/MEDIUM distance or moving is normal lead traffic, NOT an obstruction.
                # A genuine blockage is:
                # - Pedestrians, cyclists, or physical barriers directly in the corridor
                # - OR stationary/stopped vehicle at NEAR or critical proximity (gy > 0.65 H or prox in ["NEAR", "MEDIUM"])
                is_vulnerable_actor = cname in ["person", "cyclist", "rider", "traffic cone", "barrier"]
                is_stopped_in_path = (
                    ("stationary" in motion or det.get("track_age", 1) < 2)
                    and (gy >= frame_height * 0.62 or prox in ["NEAR", "MEDIUM"])
                    and occ_ratio >= self.partial_blockage_occupancy_ratio
                )

                if is_vulnerable_actor or is_stopped_in_path:
                    blocking_ids.append(track_id)
                    blocking_classes.append(cname)
                    if occ_ratio > max_occupancy_ratio:
                        max_occupancy_ratio = occ_ratio
            else:
                # Classify lateral lane assignment
                if gx < frame_width * 0.40:
                    det["lane_assignment"] = "LEFT_ADJACENT"
                elif gx > frame_width * 0.60:
                    det["lane_assignment"] = "RIGHT_ADJACENT"
                else:
                    det["lane_assignment"] = "EGO_LANE"

        # 2. Record Surface Defects as Road Surface Hazards (Separated from Impassable Blockages)
        if road_damages:
            for dmg in road_damages:
                if dmg.get("in_corridor") or dmg.get("path_relation") == "INSIDE_DRIVING_PATH":
                    code = dmg.get("damage_code", "D40")
                    surface_hazards.append(code)

        # 3. Available Lateral Clearance
        available_clearance_px = max(0.0, (1.0 - max_occupancy_ratio) * ego_bottom_width)

        # 4. Assess Alternative Lane Availability
        alt_candidates = []

        # Check Left Lane
        left_occupied = any(
            d.get("lane_assignment") == "LEFT_ADJACENT" and d.get("proximity") in ["NEAR", "MEDIUM"]
            for d in detections
        )
        if not left_occupied:
            alt_candidates.append("LEFT_LANE_CLEAR_CANDIDATE")
        else:
            alt_candidates.append("LEFT_LANE_OCCUPIED")

        # Check Right Lane
        right_occupied = any(
            d.get("lane_assignment") == "RIGHT_ADJACENT" and d.get("proximity") in ["NEAR", "MEDIUM"]
            for d in detections
        )
        if not right_occupied:
            alt_candidates.append("RIGHT_LANE_CLEAR_CANDIDATE")
        else:
            alt_candidates.append("RIGHT_LANE_OCCUPIED")

        # 5. Classify Blockage State & Generate Evidence
        if max_occupancy_ratio >= self.full_blockage_occupancy_ratio:
            state = "FULLY_OBSTRUCTED"
            primary_blocker = blocking_classes[0].upper() if blocking_classes else "OBSTACLE"
            reason = f"Ego lane FULLY BLOCKED by stationary {primary_blocker} (occupancy: {int(max_occupancy_ratio*100)}%)"
            conf = 0.92
        elif max_occupancy_ratio >= self.partial_blockage_occupancy_ratio:
            state = "PARTIALLY_OBSTRUCTED"
            primary_blocker = blocking_classes[0].upper() if blocking_classes else "OBSTACLE"
            reason = f"Ego lane PARTIALLY OBSTRUCTED by {primary_blocker} ({int(available_clearance_px)}px lateral clearance remaining)"
            conf = 0.85
        else:
            state = "CLEAR"
            if "D40" in surface_hazards:
                reason = "Ego driving corridor free of physical obstacles (POTHOLE surface roughness ahead)"
            else:
                reason = "Ego driving corridor free of stationary blockages"
            conf = 0.95

        return BlockedLaneEvent(
            lane_id="EGO_LANE",
            is_ego_lane=True,
            blockage_state=state,
            blocking_object_ids=blocking_ids,
            blocking_classes=list(set(blocking_classes)),
            available_lateral_clearance_px=round(available_clearance_px, 1),
            alternative_lane_candidates=alt_candidates,
            evidence_reason=reason,
            confidence=conf
        )
