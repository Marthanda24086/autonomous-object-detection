"""
Real-Time HUD Dashboard and Multi-Layer Road Perception Visualization Module.

Features:
- Resolution-adaptive scaling for 720p, 1080p, and 4K UHD video frames.
- System Safety Halo / Alert Border (Green, Yellow, Red).
- Drivable Road Surface, Sidewalks, and Smoothed Road Boundary Overlays.
- 3-Lane Navigation Corridor and Adaptive Path Polygons.
- Lane Markings and Departure Alerts (CENTERED, DEPARTING_LEFT, DEPARTING_RIGHT).
- Road Dividers, Medians, and Guardrails.
- Side Roads, Branching Paths, and Intersections.
- Potholes and Road Damage (RDD2022 categories: D40, D00, D10, D20).
- Roadside Objects vs. Active Corridor Obstacles.
- Dynamic HUD Telemetry Side Panel with modular toggles.
"""

from typing import Dict, List, Any, Optional, Tuple
import cv2
import numpy as np
import src.config as config
from src.perception.bev_projection import BirdEyeViewProjector


class DashboardVisualizer:
    """
    Renders clean, resolution-adaptive HUD overlays and perception graphics
    for autonomous road navigation and hazard perception.
    """

    def __init__(
        self,
        show_corridor: bool = True,
        show_lanes: bool = False,
        show_road: bool = True,
        show_dividers: bool = True,
        show_intersections: bool = True,
        show_damage: bool = True,
        show_traffic: bool = True,
        show_hud: bool = True,
        show_bev: bool = True
    ):
        """
        Initialize DashboardVisualizer.

        Args:
            show_corridor: Whether to render central navigation corridor.
            show_lanes: Whether to render detected lane lines.
            show_road: Whether to render road surface boundaries and drivable area.
            show_dividers: Whether to render road dividers and guardrails.
            show_intersections: Whether to render side roads and intersections.
            show_damage: Whether to render detected potholes and road defects.
            show_traffic: Whether to render traffic signals and signs.
            show_hud: Whether to render HUD telemetry panel.
            show_bev: Whether to render Bird's-Eye-View (BEV) top-down radar map inset.
        """
        self.show_corridor = show_corridor
        self.show_lanes = show_lanes
        self.show_road = show_road
        self.show_dividers = show_dividers
        self.show_intersections = show_intersections
        self.show_damage = show_damage
        self.show_traffic = show_traffic
        self.show_hud = show_hud
        self.show_bev = show_bev
        self.bev_projector = BirdEyeViewProjector(bev_width=220, bev_height=260)

    def render(
        self,
        frame: np.ndarray,
        risk_result: Dict[str, Any],
        lane_info: Optional[Dict[str, Any]] = None,
        road_info: Optional[Dict[str, Any]] = None,
        dividers: Optional[List[Dict[str, Any]]] = None,
        intersection_info: Optional[Dict[str, Any]] = None,
        road_damages: Optional[List[Dict[str, Any]]] = None,
        corridor_info: Optional[Dict[str, Any]] = None,
        perf_metrics: Optional[Dict[str, float]] = None,
        model_name: str = config.DEFAULT_MODEL_NAME,
        device_desc: str = config.HARDWARE_DESCRIPTION
    ) -> np.ndarray:
        """
        Renders perception overlays onto the video frame with resolution-adaptive scaling.
        """
        if frame is None or frame.size == 0:
            return frame

        canvas = frame.copy()
        h, w = canvas.shape[:2]

        # Resolution scaling factor: normalized to 1280px standard width
        scale = max(0.5, float(w) / 1280.0)

        # 0. System Safety Alert Halo Border
        self._draw_safety_border(canvas, w, h, risk_result.get("overall_status", config.STATUS_SAFE), scale)

        # 1. Road Surface & Drivable Region Overlay
        if self.show_road and road_info and road_info.get("available"):
            overlay_road = road_info.get("overlay")
            if overlay_road is not None and overlay_road.shape[:2] == (h, w):
                cv2.addWeighted(overlay_road, 0.22, canvas, 0.78, 0, canvas)

        # 2. Side Roads & Intersections Overlay
        if self.show_intersections and intersection_info and intersection_info.get("detected"):
            self._draw_intersections(canvas, intersection_info, scale)

        # 3. Primary Navigation Corridor (Clean 3-Lane Corridor)
        if self.show_corridor:
            self._draw_navigation_corridor(canvas, w, h, scale, corridor_info)

        # 4. Road Lane Lines
        if self.show_lanes and lane_info and lane_info.get("valid"):
            self._draw_lane_lines(canvas, lane_info, scale)

        # 5. Road Dividers & Medians
        if self.show_dividers and dividers:
            self._draw_dividers(canvas, dividers, scale)

        # 6. Potholes & Road Damage Overlays
        if self.show_damage and road_damages:
            self._draw_road_damage(canvas, road_damages, scale)

        # 7. Object Detections (Vehicles, Pedestrians, Cyclists)
        processed_detections = risk_result.get("processed_detections", [])
        for det in processed_detections:
            self._draw_object_detection(canvas, det, scale)

        # 8. Top Title Banner
        self._draw_top_banner(canvas, w, scale, model_name, device_desc, perf_metrics)

        # 9. Heads-Up Display (HUD) Telemetry Side Panel
        if self.show_hud:
            self._draw_hud_panel(
                canvas=canvas,
                risk_result=risk_result,
                detections=processed_detections,
                lane_info=lane_info,
                road_info=road_info,
                intersection_info=intersection_info,
                road_damages=road_damages,
                perf_metrics=perf_metrics,
                scale=scale
            )

        # 10. Bird's-Eye-View (BEV) Top-Down Inset (Top-Right)
        if self.show_bev and w >= 640 and h >= 480:
            self._draw_bev_inset(
                canvas=canvas,
                frame_w=w,
                frame_h=h,
                detections=processed_detections,
                lane_info=lane_info,
                road_damages=road_damages,
                scale=scale
            )

        return canvas

    def _draw_safety_border(self, canvas: np.ndarray, width: int, height: int, status: str, scale: float) -> None:
        """Draws risk-colored border around the perimeter of the frame."""
        border_thick = max(3, int(4 * scale))
        if status == config.STATUS_STOP:
            color = config.COLOR_STOP
        elif status == config.STATUS_CAUTION:
            color = config.COLOR_CAUTION
        elif status in [config.STATUS_PERCEPTION_DEGRADED, config.STATUS_LOW_VISIBILITY]:
            color = config.COLOR_DEGRADED
        elif status == config.STATUS_UNKNOWN:
            color = config.COLOR_UNKNOWN
        else:
            color = config.COLOR_SAFE
        cv2.rectangle(canvas, (0, 0), (width - 1, height - 1), color, border_thick)

    def _draw_navigation_corridor(
        self,
        canvas: np.ndarray,
        width: int,
        height: int,
        scale: float,
        corridor_info: Optional[Dict[str, Any]] = None
    ) -> None:
        """Renders the true geometric perspective corridor polygon."""
        poly_pts = None
        if corridor_info:
            poly_data = corridor_info.get("corridor_polygon") or corridor_info.get("polygon")
            if poly_data and len(poly_data) >= 3:
                poly_pts = np.array(poly_data, dtype=np.int32)

        if poly_pts is None:
            # Fallback perspective trapezoid converging toward vanishing point
            poly_pts = np.array([
                [int(width * 0.28), height],
                [int(width * 0.42), int(height * 0.55)],
                [int(width * 0.58), int(height * 0.55)],
                [int(width * 0.72), height]
            ], dtype=np.int32)

        # Draw semi-transparent corridor overlay
        overlay = canvas.copy()
        cv2.fillPoly(overlay, [poly_pts], config.COLOR_CORRIDOR)
        cv2.addWeighted(overlay, 0.16, canvas, 0.84, 0, canvas)

        # Draw crisp corridor boundary contour
        line_thick = max(2, int(2.5 * scale))
        cv2.polylines(canvas, [poly_pts], isClosed=True, color=config.COLOR_CORRIDOR, thickness=line_thick, lineType=cv2.LINE_AA)

        # Zone Labels & Divider Markers
        x_min = int(np.min(poly_pts[:, 0]))
        y_min = int(np.min(poly_pts[:, 1]))
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.40, 0.52 * scale)
        text_thick = max(1, int(1.5 * scale))
        y_text = y_min + int(32 * scale)

        cv2.putText(canvas, "LEFT LANE", (int(width * 0.10), y_text), font, font_scale, (190, 190, 190), text_thick, cv2.LINE_AA)
        cv2.putText(canvas, "PRIMARY CORRIDOR", (x_min + int(25 * scale), y_text), font, font_scale * 1.1, config.COLOR_CORRIDOR, text_thick + 1, cv2.LINE_AA)
        cv2.putText(canvas, "RIGHT LANE", (int(width * 0.75), y_text), font, font_scale, (190, 190, 190), text_thick, cv2.LINE_AA)

    def _draw_lane_lines(self, canvas: np.ndarray, lane_info: Dict[str, Any], scale: float) -> None:
        """Draws detected road lane curves."""
        left_pts = lane_info.get("left_lane", [])
        right_pts = lane_info.get("right_lane", [])
        line_thick = max(2, int(3.0 * scale))

        if len(left_pts) >= 2:
            left_np = np.array(left_pts, dtype=np.int32)
            cv2.polylines(canvas, [left_np], isClosed=False, color=config.COLOR_LANE_LEFT, thickness=line_thick, lineType=cv2.LINE_AA)

        if len(right_pts) >= 2:
            right_np = np.array(right_pts, dtype=np.int32)
            cv2.polylines(canvas, [right_np], isClosed=False, color=config.COLOR_LANE_RIGHT, thickness=line_thick, lineType=cv2.LINE_AA)

    def _draw_intersections(self, canvas: np.ndarray, intersection_info: Dict[str, Any], scale: float) -> None:
        """Highlights branching side-road regions and cross-traffic entry zones."""
        for poly in intersection_info.get("branch_polygons", []):
            overlay = canvas.copy()
            cv2.fillPoly(overlay, [poly], config.COLOR_INTERSECTION)
            cv2.addWeighted(overlay, 0.25, canvas, 0.75, 0, canvas)
            cv2.polylines(canvas, [poly], isClosed=True, color=config.COLOR_INTERSECTION, thickness=max(2, int(2.5 * scale)), lineType=cv2.LINE_AA)

        for ez in intersection_info.get("entry_zones", []):
            x1, y1, x2, y2 = ez
            cv2.rectangle(canvas, (x1, y1), (x2, y2), config.COLOR_INTERSECTION, max(1, int(1.5 * scale)), cv2.LINE_AA)
            font = cv2.FONT_HERSHEY_SIMPLEX
            cv2.putText(canvas, "JUNCTION ENTRY", (x1 + 5, y1 + int(20 * scale)), font, max(0.35, 0.42 * scale), config.COLOR_INTERSECTION, 1, cv2.LINE_AA)

    def _draw_dividers(self, canvas: np.ndarray, dividers: List[Dict[str, Any]], scale: float) -> None:
        """Renders road divider and guardrail boundaries."""
        for div in dividers:
            x1, y1, x2, y2 = div["bbox"]
            label = div.get("label", "Road Divider")
            box_thick = max(2, int(2.0 * scale))
            cv2.rectangle(canvas, (x1, y1), (x2, y2), config.COLOR_DIVIDER, box_thick, cv2.LINE_AA)

            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = max(0.35, 0.40 * scale)
            badge_text = f"[{div['lateral_position']}] {label}"
            cv2.putText(canvas, badge_text, (x1, max(15, y1 - 5)), font, font_scale, config.COLOR_DIVIDER, 1, cv2.LINE_AA)

    def _draw_road_damage(self, canvas: np.ndarray, road_damages: List[Dict[str, Any]], scale: float) -> None:
        """Renders detected potholes, cracks, and surface damage indicators."""
        for dmg in road_damages:
            x1, y1, x2, y2 = dmg["bbox"]
            code = dmg.get("damage_code", "D40")
            dtype = dmg.get("damage_type", "Pothole")
            conf = int(dmg.get("confidence", 0.0) * 100)
            in_corr = dmg.get("in_corridor", False)

            color = config.COLOR_POTHOLE if code == "D40" else config.COLOR_CRACK
            box_thick = max(2, int(2.5 * scale))
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, box_thick, cv2.LINE_AA)

            tag = f"[HAZARD: {dtype}] ({conf}%)"
            if in_corr:
                tag += " [IN-PATH!]"

            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = max(0.38, 0.44 * scale)
            (tw, th), _ = cv2.getTextSize(tag, font, font_scale, 1)

            cv2.rectangle(canvas, (x1, max(0, y1 - th - 6)), (x1 + tw + 6, max(0, y1)), color, -1)
            cv2.putText(canvas, tag, (x1 + 3, max(th + 2, y1 - 3)), font, font_scale, (255, 255, 255), 1, cv2.LINE_AA)

    def _draw_object_detection(self, canvas: np.ndarray, det: Dict[str, Any], scale: float) -> None:
        """Renders bounding box, risk-colored badge, class name, ID, proximity, and motion."""
        # Avoid double-rendering road hazard if dedicated damage overlay is active
        if det.get("super_category") == "road_hazard" and self.show_damage:
            return

        x1, y1, x2, y2 = [int(v) for v in det["bbox"]]
        class_name = det["class_name"].capitalize()
        confidence = det["confidence"]
        track_id = det.get("track_id")
        proximity = det.get("proximity", "FAR")
        risk = det.get("risk", config.STATUS_SAFE)
        motion = det.get("motion", "stationary")
        tl_state = det.get("traffic_light_state")
        is_roadside = det.get("is_roadside", False)

        # Color based on risk state
        if risk == config.STATUS_STOP:
            color = config.COLOR_STOP
        elif risk == config.STATUS_CAUTION:
            color = config.COLOR_CAUTION
        else:
            color = config.COLOR_ROADSIDE if is_roadside else config.COLOR_SAFE

        box_thick = max(2, int(2.5 * scale))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, box_thick, cv2.LINE_AA)

        id_str = f" #{track_id}" if track_id is not None else ""
        tl_tag = f" [{tl_state}]" if tl_state and tl_state != config.TL_COLOR_UNKNOWN else ""
        side_tag = " (Roadside)" if is_roadside else ""
        label_line1 = f"{class_name}{id_str}{tl_tag}{side_tag} ({int(confidence * 100)}%)"
        label_line2 = f"Prox: {proximity} | Risk: {risk}"

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.40, 0.46 * scale)
        text_thick = max(1, int(1.4 * scale))

        (w1, h1), _ = cv2.getTextSize(label_line1, font, font_scale, text_thick)
        (w2, h2), _ = cv2.getTextSize(label_line2, font, font_scale, text_thick)
        box_width = max(w1, w2) + int(12 * scale)
        box_height = h1 + h2 + int(14 * scale)

        # Dynamic boundary-aware badge positioning to prevent off-screen clipping
        badge_x1 = max(0, min(canvas.shape[1] - box_width - 2, x1))
        if y1 < box_height + int(38 * scale):
            badge_y1 = min(canvas.shape[0] - box_height - 2, y2 + int(4 * scale))
        else:
            badge_y1 = max(0, y1 - box_height - int(4 * scale))
        badge_y2 = badge_y1 + box_height

        cv2.rectangle(canvas, (badge_x1, badge_y1), (badge_x1 + box_width, badge_y2), color, -1)
        text_color = (0, 0, 0) if risk == config.STATUS_CAUTION else (255, 255, 255)

        cv2.putText(canvas, label_line1, (badge_x1 + int(6 * scale), badge_y1 + h1 + int(4 * scale)), font, font_scale, text_color, text_thick, cv2.LINE_AA)
        cv2.putText(canvas, label_line2, (badge_x1 + int(6 * scale), badge_y1 + h1 + h2 + int(9 * scale)), font, font_scale, text_color, text_thick, cv2.LINE_AA)

        if motion and motion not in ["N/A", "stationary"]:
            cv2.putText(canvas, f"[{motion}]", (x1, min(canvas.shape[0] - 5, y2 + int(18 * scale))), font, font_scale * 0.90, config.COLOR_ACCENT, text_thick, cv2.LINE_AA)

    def _draw_top_banner(
        self,
        canvas: np.ndarray,
        width: int,
        scale: float,
        model_name: str,
        device_desc: str,
        perf_metrics: Optional[Dict[str, float]]
    ) -> None:
        """Renders top title and hardware performance bar with fast local ROI blending."""
        header_h = min(canvas.shape[0], int(36 * scale))
        sub = canvas[0:header_h, 0:width]
        banner_bg = np.full_like(sub, config.COLOR_PANEL_BG)
        cv2.addWeighted(banner_bg, 0.85, sub, 0.15, 0, sub)

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.45, 0.55 * scale)
        font_sub = max(0.38, 0.44 * scale)
        text_thick = max(1, int(1.5 * scale))

        fps_val = perf_metrics.get("fps", 0.0) if perf_metrics else 0.0
        tot_ms = perf_metrics.get("total_ms", 0.0) if perf_metrics else 0.0

        title = "AUTONOMOUS ROAD PERCEPTION & HAZARD SYSTEM"
        cv2.putText(canvas, title, (int(20 * scale), int(24 * scale)), font, font_scale, (255, 255, 255), text_thick + 1, cv2.LINE_AA)

        hw_info = f"[{model_name.upper()}] {device_desc} | FPS: {fps_val:.1f} ({tot_ms:.1f} ms)"
        right_x = max(int(width * 0.45), width - int(560 * scale))
        cv2.putText(canvas, hw_info, (right_x, int(23 * scale)), font, font_sub, (200, 225, 255), text_thick, cv2.LINE_AA)

    def _draw_hud_panel(
        self,
        canvas: np.ndarray,
        risk_result: Dict[str, Any],
        detections: List[Dict[str, Any]],
        lane_info: Optional[Dict[str, Any]],
        road_info: Optional[Dict[str, Any]],
        intersection_info: Optional[Dict[str, Any]],
        road_damages: Optional[List[Dict[str, Any]]],
        perf_metrics: Optional[Dict[str, float]],
        scale: float
    ) -> None:
        """Renders comprehensive HUD telemetry panel on the left with local ROI blending."""
        panel_x1 = int(18 * scale)
        panel_y1 = int(48 * scale)
        panel_w = int(295 * scale)
        panel_h = int(360 * scale)

        h, w = canvas.shape[:2]
        if panel_y1 + panel_h > h:
            panel_h = max(10, h - panel_y1 - int(10 * scale))

        # Local ROI blending
        px2 = min(w, panel_x1 + panel_w)
        py2 = min(h, panel_y1 + panel_h)
        if px2 > panel_x1 and py2 > panel_y1:
            panel_sub = canvas[panel_y1:py2, panel_x1:px2]
            pbg = np.full_like(panel_sub, config.COLOR_PANEL_BG)
            cv2.addWeighted(pbg, 0.85, panel_sub, 0.15, 0, panel_sub)

        border_thick = max(1, int(1.2 * scale))
        cv2.rectangle(canvas, (panel_x1, panel_y1), (panel_x1 + panel_w, panel_y1 + panel_h), (80, 80, 80), border_thick)

        overall_status = risk_result.get("overall_status", config.STATUS_SAFE)
        primary_hazard = risk_result.get("primary_hazard")
        primary_damage = risk_result.get("primary_road_damage")

        if overall_status == config.STATUS_STOP:
            status_bg = config.COLOR_STOP
            status_fg = (255, 255, 255)
        elif overall_status == config.STATUS_CAUTION:
            status_bg = config.COLOR_CAUTION
            status_fg = (0, 0, 0)
        elif overall_status in [config.STATUS_PERCEPTION_DEGRADED, config.STATUS_LOW_VISIBILITY]:
            status_bg = config.COLOR_DEGRADED
            status_fg = (255, 255, 255)
        elif overall_status == config.STATUS_UNKNOWN:
            status_bg = config.COLOR_UNKNOWN
            status_fg = (255, 255, 255)
        else:
            status_bg = config.COLOR_SAFE
            status_fg = (255, 255, 255)

        badge_rect_y1 = panel_y1 + int(10 * scale)
        badge_rect_y2 = badge_rect_y1 + int(32 * scale)
        cv2.rectangle(canvas, (panel_x1 + int(10 * scale), badge_rect_y1), (panel_x1 + panel_w - int(10 * scale), badge_rect_y2), status_bg, -1)

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.45, 0.58 * scale)
        font_sub = max(0.38, 0.44 * scale)
        text_thick = max(1, int(1.5 * scale))

        status_text = f"STATUS: [ {overall_status} ]"
        cv2.putText(canvas, status_text, (panel_x1 + int(32 * scale), badge_rect_y1 + int(22 * scale)), font, font_scale, status_fg, text_thick + 1, cv2.LINE_AA)

        # Performance Metrics
        fps_val = perf_metrics.get("fps", 0.0) if perf_metrics else 0.0
        tot_ms = perf_metrics.get("total_ms", 0.0) if perf_metrics else 0.0
        frame_id = int(perf_metrics.get("frame_id", 0)) if perf_metrics else 0
        curr_y = badge_rect_y2 + int(20 * scale)
        if frame_id > 0:
            cv2.putText(canvas, f"Frame #{frame_id} | FPS: {fps_val:.1f} ({tot_ms:.1f}ms)", (panel_x1 + int(15 * scale), curr_y), font, font_sub, config.COLOR_TEXT, text_thick, cv2.LINE_AA)
        else:
            cv2.putText(canvas, f"FPS: {fps_val:.1f} | Latency: {tot_ms:.1f} ms", (panel_x1 + int(15 * scale), curr_y), font, font_sub, config.COLOR_TEXT, text_thick, cv2.LINE_AA)

        # Road Surface & Lane Departure Status
        curr_y += int(17 * scale)
        road_status = f"Road: {road_info.get('curvature', 'STRAIGHT')}" if road_info else "Road: Nominal"
        dep_status = lane_info.get("departure_status", "CENTERED") if lane_info else "CENTERED"
        cv2.putText(canvas, f"{road_status} | Lane: {dep_status}", (panel_x1 + int(15 * scale), curr_y), font, font_sub, (180, 220, 255), text_thick, cv2.LINE_AA)

        # Blocked Lane Intelligence
        blocked_ev = risk_result.get("blocked_lane_event")
        if blocked_ev:
            b_state = getattr(blocked_ev, "blockage_state", None) or (blocked_ev.get("blockage_state") if isinstance(blocked_ev, dict) else "CLEAR")
            b_clearance = getattr(blocked_ev, "available_lateral_clearance_px", 0.0) or (blocked_ev.get("available_lateral_clearance_px", 0.0) if isinstance(blocked_ev, dict) else 0.0)
            curr_y += int(16 * scale)
            b_col = config.COLOR_STOP if b_state == "FULLY_OBSTRUCTED" else (config.COLOR_CAUTION if b_state == "PARTIALLY_OBSTRUCTED" else (180, 255, 180))
            cv2.putText(canvas, f"Ego Lane: {b_state}", (panel_x1 + int(15 * scale), curr_y), font, font_sub, b_col, text_thick, cv2.LINE_AA)

        # Separator line
        curr_y += int(9 * scale)
        cv2.line(canvas, (panel_x1 + int(10 * scale), curr_y), (panel_x1 + panel_w - int(10 * scale), curr_y), (70, 70, 70), border_thick)

        # Obstacle & Hazard Counts
        curr_y += int(17 * scale)
        dmg_count = len(road_damages) if road_damages else 0
        cv2.putText(canvas, f"Obstacles: {len(detections)} | Hazards: {dmg_count}", (panel_x1 + int(15 * scale), curr_y), font, font_sub, config.COLOR_TEXT, text_thick, cv2.LINE_AA)

        counts: Dict[str, int] = {}
        for det in detections:
            cname = det["class_name"].capitalize()
            counts[cname] = counts.get(cname, 0) + 1

        curr_y += int(16 * scale)
        if counts:
            for cls_name, cnt in list(counts.items())[:3]:
                cv2.putText(canvas, f"  • {cls_name}: {cnt}", (panel_x1 + int(15 * scale), curr_y), font, font_sub * 0.95, (180, 220, 255), text_thick, cv2.LINE_AA)
                curr_y += int(16 * scale)
        else:
            cv2.putText(canvas, "  • (No obstacle threats)", (panel_x1 + int(15 * scale), curr_y), font, font_sub * 0.90, (140, 140, 140), text_thick, cv2.LINE_AA)
            curr_y += int(16 * scale)

        # Primary Hazard or Road Damage Alert
        if primary_damage is not None:
            curr_y += int(5 * scale)
            dtype = primary_damage.get("damage_type", "Pothole")
            dprox = primary_damage.get("proximity", "FAR")
            cv2.putText(canvas, f"Surface Hazard: {dtype}", (panel_x1 + int(15 * scale), curr_y), font, font_sub, config.COLOR_POTHOLE, text_thick, cv2.LINE_AA)
            curr_y += int(15 * scale)
            cv2.putText(canvas, f"Hazard Proximity: {dprox} [IN-PATH]", (panel_x1 + int(15 * scale), curr_y), font, font_sub * 0.90, (200, 200, 200), text_thick, cv2.LINE_AA)
        elif primary_hazard is not None and overall_status != config.STATUS_SAFE:
            curr_y += int(5 * scale)
            haz_cls = primary_hazard["class_name"].capitalize()
            haz_prox = primary_hazard.get("proximity", "FAR")
            haz_corr = "Corridor" if primary_hazard.get("in_corridor") else "Side Lane"
            cv2.putText(canvas, f"Primary Hazard: {haz_cls}", (panel_x1 + int(15 * scale), curr_y), font, font_sub, status_bg, text_thick, cv2.LINE_AA)
            curr_y += int(15 * scale)
            cv2.putText(canvas, f"Location: {haz_prox} ({haz_corr})", (panel_x1 + int(15 * scale), curr_y), font, font_sub * 0.90, (200, 200, 200), text_thick, cv2.LINE_AA)

    def _draw_bev_inset(
        self,
        canvas: np.ndarray,
        frame_w: int,
        frame_h: int,
        detections: List[Dict[str, Any]],
        lane_info: Optional[Dict[str, Any]],
        road_damages: Optional[List[Dict[str, Any]]],
        scale: float
    ) -> None:
        """Renders Bird's-Eye-View (BEV) radar display as a Picture-in-Picture inset in the top-right."""
        bev_canvas = self.bev_projector.render_bev_canvas(
            frame_w=frame_w,
            frame_h=frame_h,
            detections=detections,
            lane_info=lane_info,
            road_damages=road_damages
        )
        bh, bw = bev_canvas.shape[:2]

        # Position in top-right corner
        margin = int(18 * scale)
        x2 = frame_w - margin
        x1 = x2 - bw
        y1 = int(48 * scale)
        y2 = y1 + bh

        if x1 >= 0 and y2 <= frame_h:
            # Alpha blend onto canvas
            roi = canvas[y1:y2, x1:x2]
            cv2.addWeighted(roi, 0.15, bev_canvas, 0.85, 0, roi)

