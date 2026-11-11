"""
Multi-Hazard Collision and Road Safety Risk Assessment Module.

Evaluates obstacle collision hazard, road damage hazards (potholes/cracks),
road divider encroachments, side-road crossing hazards, lane departure warnings,
and traffic signal states.
Employs safety hysteresis to prevent rapid state oscillations, outputting explainable
human-readable rationales.
"""

from typing import Dict, List, Tuple, Any, Optional
import src.config as config


class RiskAssessor:
    """
    Rule-based, explainable multi-hazard safety risk evaluator for autonomous perception.
    """

    def __init__(self, hysteresis_frames: int = 3):
        """
        Initialize the RiskAssessor.

        Args:
            hysteresis_frames: Number of safe frames required before de-escalating from STOP to SAFE.
        """
        self.hysteresis_frames = hysteresis_frames
        self.current_system_status = config.STATUS_SAFE
        self.consecutive_safe_frames = 0
        self.last_explanation = "All paths clear. Nominal cruising conditions."

    def assess_frame_risk(
        self,
        detections: List[Dict[str, Any]],
        traffic_light_state: Optional[str] = None,
        road_damages: Optional[List[Dict[str, Any]]] = None,
        dividers: Optional[List[Dict[str, Any]]] = None,
        intersection_info: Optional[Dict[str, Any]] = None,
        lane_departure_status: Optional[str] = None,
        blocked_lane_event: Optional[Any] = None,
        weather_condition: Optional[str] = None,
        perception_degraded: bool = False
    ) -> Dict[str, Any]:
        """
        Evaluates risk across all perception layers and calculates the aggregated system safety state.
        """
        risk_rank = {config.STATUS_SAFE: 0, config.STATUS_CAUTION: 1, config.STATUS_STOP: 2}
        highest_rank = 0
        primary_hazard = None
        primary_damage = None
        reasons: List[str] = []

        # 1. Traffic signal rule evaluation
        if traffic_light_state == config.TL_COLOR_RED:
            highest_rank = 2
            reasons.append("RED Traffic Light detected active: Immediate stop required")
        elif traffic_light_state == config.TL_COLOR_YELLOW:
            if highest_rank < 1:
                highest_rank = 1
                reasons.append("YELLOW Traffic Light: Prepare to stop / proceed with caution")

        # 2. Per-object risk evaluation (Vehicles, Pedestrians, Cyclists)
        for det in detections:
            cname = det["class_name"].lower()
            prox = det.get("proximity", "FAR")
            in_corr = det.get("in_corridor", False)
            motion = det.get("motion", "stationary")
            depth_trend = det.get("depth_trend", "stable")
            velocity = det.get("velocity", (0.0, 0.0))

            obj_risk, reason = self._evaluate_single_object(cname, prox, in_corr, motion, depth_trend, velocity)
            det["risk"] = obj_risk
            det["risk_reason"] = reason

            rank = risk_rank[obj_risk]
            if rank > highest_rank:
                highest_rank = rank
                primary_hazard = det
                reasons.append(reason)
            elif rank == highest_rank and primary_hazard is None and rank > 0:
                primary_hazard = det
                reasons.append(reason)

        # 3. Road Damage Hazard Evaluation (Potholes, Severe Cracks)
        if road_damages:
            for dmg in road_damages:
                dtype = dmg.get("damage_type", "Road Defect")
                dcode = dmg.get("damage_code", "D40")
                in_corr = dmg.get("in_corridor", False)
                prox = dmg.get("proximity", "FAR")

                if in_corr and dcode == "D40":  # Pothole in driving corridor
                    dmg_risk = config.STATUS_CAUTION
                    r_msg = f"Surface hazard: POTHOLE detected in driving corridor ({prox} proximity) - Reduce speed"
                elif in_corr:  # Crack in driving corridor
                    dmg_risk = config.STATUS_CAUTION
                    r_msg = f"Road defect ({dtype}) detected inside navigation corridor"
                else:
                    dmg_risk = config.STATUS_SAFE
                    r_msg = f"{dtype} outside active driving path"

                dmg["risk"] = dmg_risk
                d_rank = risk_rank[dmg_risk]
                if d_rank > highest_rank:
                    highest_rank = d_rank
                    primary_damage = dmg
                    reasons.append(r_msg)
                elif d_rank == highest_rank and primary_damage is None and d_rank > 0:
                    primary_damage = dmg
                    reasons.append(r_msg)

        # 4. Road Divider & Median Encroachment Evaluation
        if dividers:
            for div in dividers:
                if div.get("in_corridor") and div.get("proximity") in ["NEAR", "MEDIUM"]:
                    if highest_rank < 1:
                        highest_rank = 1
                        reasons.append(f"Road divider/median boundary ({div.get('label')}) encroaches driving corridor")

        # 5. Side Road / Intersection Cross-Traffic Warning
        if intersection_info and intersection_info.get("detected"):
            itype = intersection_info.get("intersection_type")
            if itype in [config.INTERSECTION_TYPE_CROSS, config.INTERSECTION_TYPE_LEFT_BRANCH, config.INTERSECTION_TYPE_RIGHT_BRANCH]:
                if highest_rank < 1:
                    highest_rank = 1
                    reasons.append(f"Side road intersection active ({itype.replace('_', ' ')}): Watch for entering cross-traffic")

        # 6. Lane Departure Warning
        if lane_departure_status in [config.LANE_STATUS_DEPARTING_LEFT, config.LANE_STATUS_DEPARTING_RIGHT]:
            if highest_rank < 1:
                highest_rank = 1
                side = "LEFT" if lane_departure_status == config.LANE_STATUS_DEPARTING_LEFT else "RIGHT"
                reasons.append(f"Lane departure warning: Vehicle drifting toward {side} lane boundary")

        # 7. Blocked Lane Intelligence Evaluation
        if blocked_lane_event is not None:
            b_state = getattr(blocked_lane_event, "blockage_state", None) or (blocked_lane_event.get("blockage_state") if isinstance(blocked_lane_event, dict) else None)
            b_reason = getattr(blocked_lane_event, "evidence_reason", None) or (blocked_lane_event.get("evidence_reason") if isinstance(blocked_lane_event, dict) else None)
            if b_state == "FULLY_OBSTRUCTED":
                highest_rank = 2
                if b_reason:
                    reasons.append(b_reason)
            elif b_state == "PARTIALLY_OBSTRUCTED":
                if highest_rank < 1:
                    highest_rank = 1
                if b_reason:
                    reasons.append(b_reason)

        # 8. Determine raw target status
        target_status_map = {0: config.STATUS_SAFE, 1: config.STATUS_CAUTION, 2: config.STATUS_STOP}
        raw_target_status = target_status_map[highest_rank]

        # Environmental & Perception Degradation Overrides
        if highest_rank == 0 and perception_degraded:
            raw_target_status = config.STATUS_PERCEPTION_DEGRADED
            reasons.append("Environmental visibility degraded: Drive with caution under reduced perception confidence")
        elif highest_rank == 0 and weather_condition == "NIGHT":
            reasons.append("Nighttime cruising conditions: Maintain safe illumination headway")

        # 9. Apply safety hysteresis to prevent rapid flickering
        if raw_target_status == config.STATUS_STOP:
            self.current_system_status = config.STATUS_STOP
            self.consecutive_safe_frames = 0
        elif raw_target_status == config.STATUS_CAUTION:
            self.current_system_status = config.STATUS_CAUTION
            self.consecutive_safe_frames = 0
        elif raw_target_status in [config.STATUS_PERCEPTION_DEGRADED, config.STATUS_LOW_VISIBILITY]:
            self.current_system_status = raw_target_status
            self.consecutive_safe_frames = 0
        else:
            self.consecutive_safe_frames += 1
            if self.consecutive_safe_frames >= self.hysteresis_frames or self.current_system_status == config.STATUS_SAFE:
                self.current_system_status = config.STATUS_SAFE

        if reasons:
            self.last_explanation = reasons[-1]
        elif self.current_system_status == config.STATUS_SAFE:
            self.last_explanation = "Driving corridor and road surface clear. Nominal cruising status."

        return {
            "overall_status": self.current_system_status,
            "explanation": self.last_explanation,
            "primary_threat_reason": self.last_explanation,
            "reasons": reasons,
            "primary_hazard": primary_hazard,
            "primary_road_damage": primary_damage,
            "blocked_lane_event": blocked_lane_event,
            "processed_detections": detections
        }

    def _evaluate_single_object(
        self,
        class_name: str,
        proximity: str,
        in_corridor: bool,
        motion: str,
        depth_trend: str,
        velocity: Tuple[float, float] = (0.0, 0.0)
    ) -> Tuple[str, str]:
        """Explainable rule engine for an individual obstacle with velocity vector weighting."""
        is_pedestrian = class_name in ["person", "cyclist", "rider"]
        is_vehicle = class_name in ["car", "truck", "bus", "motorcycle", "bicycle"]
        vx, vy = velocity
        is_approaching = ("approaching" in motion) or (depth_trend == "approaching") or (vy > 1.8)
        is_receding = ("receding" in motion) or (depth_trend == "receding") or (vy < -1.8)

        # RULE 1: Pedestrian / cyclist directly in corridor
        if is_pedestrian and in_corridor:
            if proximity in ["NEAR", "MEDIUM"]:
                if is_receding:
                    return config.STATUS_CAUTION, f"Vulnerable Road User ({class_name.upper()}) in corridor moving away (receding)"
                return config.STATUS_STOP, f"Vulnerable Road User ({class_name.upper()}) directly in driving corridor at {proximity} proximity"
            else:
                return config.STATUS_CAUTION, f"Pedestrian observed ahead in driving corridor at FAR range"

        # RULE 2: Obstacle in corridor at NEAR range
        if in_corridor and proximity == "NEAR":
            if is_receding and is_vehicle:
                return config.STATUS_CAUTION, f"Preceding vehicle ({class_name}) in corridor driving away"
            return config.STATUS_STOP, f"Obstacle ({class_name}) obstructing driving corridor at critical NEAR proximity"

        # RULE 3: Obstacle in corridor at MEDIUM range
        if in_corridor and proximity == "MEDIUM":
            if is_approaching:
                return config.STATUS_STOP, f"Obstacle ({class_name}) in corridor rapidly approaching ego-vehicle"
            return config.STATUS_CAUTION, f"Obstacle ({class_name}) located ahead in driving corridor at MEDIUM range"

        # RULE 4: Approaching obstacle outside corridor (potential lane cut-in)
        if not in_corridor and is_approaching and proximity in ["NEAR", "MEDIUM"]:
            return config.STATUS_CAUTION, f"Side obstacle ({class_name}) moving toward driving corridor at {proximity} proximity"

        # RULE 5: Stationary vehicle on adjacent lane at NEAR range
        if not in_corridor and proximity == "NEAR" and is_vehicle:
            return config.STATUS_CAUTION, f"Vehicle ({class_name}) in adjacent lane at close proximity"

        # Default: Safe nominal distance
        return config.STATUS_SAFE, f"{class_name.capitalize()} outside primary collision danger zone"
