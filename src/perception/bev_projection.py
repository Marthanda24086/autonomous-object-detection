"""
Bird's-Eye-View (BEV) Top-Down Inverse Perspective Mapping (IPM) Module.

Projects front-camera perspective detections, lane boundaries, and road hazards
onto an orthographic 2D top-down ground plane (ego-vehicle at origin).
Computes metric-calibrated longitudinal distance (0-50m) and lateral offset (±10m).
"""

from typing import Dict, List, Tuple, Optional, Any
import numpy as np
import cv2


class BirdEyeViewProjector:
    """
    Computes Inverse Perspective Mapping (IPM) to render a top-down orthographic
    radar-style Bird's-Eye-View (BEV) map showing ego-vehicle, lane corridors,
    and surrounding obstacles with velocity vectors.
    """

    def __init__(
        self,
        bev_width: int = 220,
        bev_height: int = 260,
        max_distance_m: float = 50.0,
        lateral_range_m: float = 10.0
    ):
        """
        Initialize the Bird's-Eye-View projector.

        Args:
            bev_width: Width of top-down output canvas in pixels.
            bev_height: Height of top-down output canvas in pixels.
            max_distance_m: Maximum forward range in meters (corresponds to y=0).
            lateral_range_m: Lateral width span from ego-center (± lateral_range_m).
        """
        self.bev_w = bev_width
        self.bev_h = bev_height
        self.max_dist = max_distance_m
        self.lat_range = lateral_range_m

        # Ego vehicle bottom-center anchor in BEV canvas
        self.ego_x = self.bev_w // 2
        self.ego_y = self.bev_h - 15

    def project_perspective_to_bev(
        self,
        pt_x: float,
        pt_y: float,
        frame_w: int,
        frame_h: int
    ) -> Tuple[int, int]:
        """
        Projects a bottom-ground contact point (x, y) from camera perspective
        into top-down BEV canvas coordinates (bev_x, bev_y).

        Args:
            pt_x: Pixel x in camera frame.
            pt_y: Pixel y (ground contact base) in camera frame.
            frame_w: Frame width.
            frame_h: Frame height.

        Returns:
            Tuple of (bev_x, bev_y) on BEV canvas.
        """
        horizon_y = frame_h * 0.45
        clamped_y = max(horizon_y + 1.0, min(float(frame_h), float(pt_y)))

        # 1. Longitudinal depth ratio: y near bottom (frame_h) -> near ego (dist=0); y near horizon -> far (dist=max)
        norm_depth = 1.0 - ((clamped_y - horizon_y) / (frame_h - horizon_y))
        norm_depth = max(0.0, min(1.0, norm_depth))

        # Target BEV y coordinate: 0 at top (far), ego_y at bottom (near)
        bev_y = int(self.ego_y - (self.ego_y - 20) * (norm_depth ** 1.3))

        # 2. Lateral offset: center is frame_w / 2.0
        center_x = frame_w / 2.0
        # Normalizing perspective convergence (objects near horizon converge laterally)
        perspective_dilation = 1.0 / max(0.15, (clamped_y - horizon_y) / (frame_h - horizon_y))
        norm_lat = (pt_x - center_x) / (frame_w * 0.5) * (1.0 / perspective_dilation)
        norm_lat = max(-1.2, min(1.2, norm_lat))

        bev_x = int(self.ego_x + norm_lat * (self.bev_w * 0.42))
        bev_x = max(5, min(self.bev_w - 5, bev_x))
        bev_y = max(5, min(self.bev_h - 5, bev_y))

        return bev_x, bev_y

    def render_bev_canvas(
        self,
        frame_w: int,
        frame_h: int,
        detections: List[Dict[str, Any]],
        lane_info: Optional[Dict[str, Any]] = None,
        road_damages: Optional[List[Dict[str, Any]]] = None
    ) -> np.ndarray:
        """
        Renders an orthographic Bird's-Eye-View (BEV) radar display.

        Returns:
            OpenCV BGR NumPy array (bev_h, bev_w, 3) ready to overlay onto HUD.
        """
        # Semi-transparent dark slate backdrop
        canvas = np.full((self.bev_h, self.bev_w, 3), (20, 24, 34), dtype=np.uint8)

        # Draw grid lines and metric distance arcs (10m, 20m, 30m, 40m)
        num_arcs = 4
        for i in range(1, num_arcs + 1):
            radius = int((self.ego_y - 20) * (i / float(num_arcs)))
            cv2.ellipse(canvas, (self.ego_x, self.ego_y), (radius, radius), 0, 180, 360, (45, 55, 75), 1, cv2.LINE_AA)
            dist_m = int((self.max_dist / num_arcs) * i)
            cv2.putText(canvas, f"{dist_m}m", (self.ego_x + 6, self.ego_y - radius + 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.30, (80, 95, 125), 1, cv2.LINE_AA)

        # Centerline (heading axis)
        cv2.line(canvas, (self.ego_x, self.ego_y), (self.ego_x, 20), (50, 60, 80), 1, cv2.LINE_AA)

        # Draw Lane Corridor in BEV space
        left_bev_pts = []
        right_bev_pts = []
        if lane_info and lane_info.get("valid", False):
            left_pts = lane_info.get("left_lane", [])
            right_pts = lane_info.get("right_lane", [])

            for pt in left_pts[::3]:
                bx, by = self.project_perspective_to_bev(pt[0], pt[1], frame_w, frame_h)
                left_bev_pts.append((bx, by))

            for pt in right_pts[::3]:
                bx, by = self.project_perspective_to_bev(pt[0], pt[1], frame_w, frame_h)
                right_bev_pts.append((bx, by))

            # Draw lane boundaries
            for i in range(len(left_bev_pts) - 1):
                cv2.line(canvas, left_bev_pts[i], left_bev_pts[i + 1], (220, 220, 220), 2, cv2.LINE_AA)
            for i in range(len(right_bev_pts) - 1):
                cv2.line(canvas, right_bev_pts[i], right_bev_pts[i + 1], (220, 220, 220), 2, cv2.LINE_AA)
        else:
            # Nominal lane lines (± 3.5m standard lane width)
            cv2.line(canvas, (self.ego_x - 30, self.ego_y), (self.ego_x - 22, 25), (70, 85, 110), 1, cv2.LINE_AA)
            cv2.line(canvas, (self.ego_x + 30, self.ego_y), (self.ego_x + 22, 25), (70, 85, 110), 1, cv2.LINE_AA)

        # Draw Detected Obstacles in BEV space
        for det in detections:
            bbox = det.get("bbox", [0, 0, 0, 0])
            x1, y1, x2, y2 = bbox
            cx = (x1 + x2) / 2.0
            base_y = y2  # Bottom ground contact point

            bx, by = self.project_perspective_to_bev(cx, base_y, frame_w, frame_h)

            # Determine marker color by risk or class
            risk_level = det.get("risk", "CLEAR")
            if risk_level == "CRITICAL" or det.get("hazard_level") == "CRITICAL":
                color = (0, 0, 255)      # Red
            elif risk_level == "WARNING" or det.get("hazard_level") == "WARNING":
                color = (0, 165, 255)    # Orange
            elif risk_level == "CAUTION" or det.get("hazard_level") == "CAUTION":
                color = (0, 220, 255)    # Yellow
            else:
                color = (0, 220, 100)    # Green

            cname = det.get("class_name", "").lower()
            if cname in ["person", "pedestrian"]:
                # Circular blip for pedestrians
                cv2.circle(canvas, (bx, by), 4, color, -1, cv2.LINE_AA)
                cv2.circle(canvas, (bx, by), 6, color, 1, cv2.LINE_AA)
            elif cname in ["bicycle", "motorcycle", "cyclist"]:
                cv2.circle(canvas, (bx, by), 5, (255, 180, 0), -1, cv2.LINE_AA)
            else:
                # Rectangular vehicle footprint
                cv2.rectangle(canvas, (bx - 7, by - 10), (bx + 7, by + 4), color, -1)
                cv2.rectangle(canvas, (bx - 7, by - 10), (bx + 7, by + 4), (255, 255, 255), 1)

            # Draw velocity vector arrow if available from tracker
            vx = det.get("vx", 0.0)
            vy = det.get("vy", 0.0)
            if abs(vx) > 0.5 or abs(vy) > 0.5:
                arrow_end_x = int(bx + np.clip(vx * 2.0, -20, 20))
                arrow_end_y = int(by + np.clip(vy * 2.0, -25, 25))
                cv2.arrowedLine(canvas, (bx, by), (arrow_end_x, arrow_end_y), (0, 255, 255), 1, tipLength=0.3)

        # Draw Potholes / Road Defects in BEV space
        if road_damages:
            for dam in road_damages:
                bbox = dam.get("bbox", [0, 0, 0, 0])
                cx = (bbox[0] + bbox[2]) / 2.0
                base_y = bbox[3]
                bx, by = self.project_perspective_to_bev(cx, base_y, frame_w, frame_h)
                # Jagged / cross marker for pothole
                cv2.drawMarker(canvas, (bx, by), (0, 50, 255), cv2.MARKER_TILTED_CROSS, 8, 2, cv2.LINE_AA)

        # Draw Ego Vehicle (Green arrowhead at bottom center)
        ego_pts = np.array([
            (self.ego_x, self.ego_y - 12),
            (self.ego_x - 8, self.ego_y + 5),
            (self.ego_x, self.ego_y + 2),
            (self.ego_x + 8, self.ego_y + 5)
        ], dtype=np.int32)
        cv2.fillPoly(canvas, [ego_pts], (0, 220, 100))
        cv2.polylines(canvas, [ego_pts], True, (255, 255, 255), 1, cv2.LINE_AA)

        # Header Title Banner
        cv2.putText(canvas, "BIRD'S-EYE-VIEW (BEV)", (10, 14),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 220, 255), 1, cv2.LINE_AA)
        cv2.putText(canvas, "IPM TOP-DOWN MAP", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.28, (120, 140, 170), 1, cv2.LINE_AA)

        # Outer border
        cv2.rectangle(canvas, (0, 0), (self.bev_w - 1, self.bev_h - 1), (60, 75, 105), 1)

        return canvas
