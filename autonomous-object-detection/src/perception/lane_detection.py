"""
Road Lane Detection Module using Computer Vision Techniques.

Implements robust lane boundary extraction, polynomial curve fitting for straight
and curved roads, lane center estimation, solid vs. dashed line differentiation,
lane departure warning (CENTERED, DEPARTING_LEFT, DEPARTING_RIGHT, LANE_UNKNOWN),
and temporal moving-average smoothing.
"""

import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import src.config as config


class LaneDetector:
    """
    OpenCV-based road lane detector with curved-boundary polynomial fitting,
    marking type analysis, and temporal smoothing.
    """

    def __init__(
        self,
        smoothing_frames: int = config.LANE_SMOOTHING_FRAMES,
        departure_threshold: int = config.LANE_DEPARTURE_THRESHOLD_PX
    ):
        """
        Initialize the LaneDetector.

        Args:
            smoothing_frames: Number of previous frames to smooth lane lines over.
            departure_threshold: Pixel offset from lane center triggering a departure alert.
        """
        self.smoothing_frames = smoothing_frames
        self.departure_threshold = departure_threshold

        # History buffers for temporal smoothing
        self.left_lines_history: List[np.ndarray] = []
        self.right_lines_history: List[np.ndarray] = []
        self.last_valid_result: Optional[Dict[str, Any]] = None

    def detect_lanes(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Processes an image frame to detect road lane markings and driving boundaries.

        Args:
            frame: OpenCV BGR NumPy frame.

        Returns:
            Dictionary containing:
            - 'valid': bool
            - 'left_lane': List of [x, y] coordinates
            - 'right_lane': List of [x, y] coordinates
            - 'lane_center_x': float
            - 'lane_width_px': float
            - 'departure_status': 'CENTERED', 'DEPARTING_LEFT', 'DEPARTING_RIGHT', or 'LANE_UNKNOWN'
            - 'departure_offset_px': float
            - 'marking_type_left': 'SOLID' or 'DASHED'
            - 'marking_type_right': 'SOLID' or 'DASHED'
            - 'confidence': float
            - 'polygon': List of polygon vertices for the drivable corridor
        """
        if frame is None or frame.size == 0:
            return self._empty_result()

        h, w = frame.shape[:2]

        try:
            # 1. Grayscale & Noise Reduction
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (config.LANE_GAUSSIAN_KERNEL, config.LANE_GAUSSIAN_KERNEL), 0)

            # 2. Canny Edge Detection
            edges = cv2.Canny(blurred, config.LANE_CANNY_LOW, config.LANE_CANNY_HIGH)

            # 3. Trapezoidal Region of Interest (ROI) Mask
            roi_mask = np.zeros_like(edges)
            roi_vertices = np.array([[
                (int(w * 0.08), h),
                (int(w * 0.40), int(h * 0.55)),
                (int(w * 0.60), int(h * 0.55)),
                (int(w * 0.92), h)
            ]], dtype=np.int32)
            cv2.fillPoly(roi_mask, roi_vertices, 255)
            masked_edges = cv2.bitwise_and(edges, roi_mask)

            # 4. Probabilistic Hough Line Transform
            lines = cv2.HoughLinesP(
                masked_edges,
                rho=1,
                theta=np.pi / 180,
                threshold=30,
                minLineLength=config.LANE_MIN_LINE_LEN,
                maxLineGap=config.LANE_MAX_LINE_GAP
            )

            if lines is None or len(lines) == 0:
                return self._fallback_smoothed_or_empty()

            # 5. Partition lines into left and right lane candidates by slope
            left_points_x, left_points_y = [], []
            right_points_x, right_points_y = [], []
            left_segments = 0
            right_segments = 0

            for line in lines:
                x1, y1, x2, y2 = line[0] if (hasattr(line, "shape") and len(line.shape) > 1) else line
                if x2 == x1:
                    continue
                slope = (y2 - y1) / (x2 - x1)
                # Filter out nearly horizontal lines
                if abs(slope) < 0.35 or abs(slope) > 3.5:
                    continue

                # In image coordinates, negative slope = left lane, positive slope = right lane
                if slope < 0 and x1 < w * 0.53 and x2 < w * 0.53:
                    left_points_x.extend([x1, x2])
                    left_points_y.extend([y1, y2])
                    left_segments += 1
                elif slope > 0 and x1 > w * 0.47 and x2 > w * 0.47:
                    right_points_x.extend([x1, x2])
                    right_points_y.extend([y1, y2])
                    right_segments += 1

            y_eval_bottom = h
            y_eval_top = int(h * 0.58)
            y_vals = np.linspace(y_eval_top, y_eval_bottom, 25)

            # 6. Fit Left Lane (Prefer 2nd degree for curves if points >= 4, else linear)
            left_fit = None
            if len(left_points_x) >= 2:
                try:
                    deg = 2 if len(left_points_x) >= 4 else 1
                    left_fit = np.polyfit(left_points_y, left_points_x, deg=deg)
                except Exception:
                    try:
                        left_fit = np.polyfit(left_points_y, left_points_x, deg=1)
                    except Exception:
                        left_fit = None

            # 7. Fit Right Lane
            right_fit = None
            if len(right_points_x) >= 2:
                try:
                    deg = 2 if len(right_points_x) >= 4 else 1
                    right_fit = np.polyfit(right_points_y, right_points_x, deg=deg)
                except Exception:
                    try:
                        right_fit = np.polyfit(right_points_y, right_points_x, deg=1)
                    except Exception:
                        right_fit = None

            # Temporal smoothing update (pad linear fits if degrees differ)
            if left_fit is not None:
                if len(left_fit) == 2:
                    left_fit = np.array([0.0, left_fit[0], left_fit[1]])
                self.left_lines_history.append(left_fit)
                if len(self.left_lines_history) > self.smoothing_frames:
                    self.left_lines_history.pop(0)

            if right_fit is not None:
                if len(right_fit) == 2:
                    right_fit = np.array([0.0, right_fit[0], right_fit[1]])
                self.right_lines_history.append(right_fit)
                if len(self.right_lines_history) > self.smoothing_frames:
                    self.right_lines_history.pop(0)

            # Use smoothed fits if available
            smoothed_left_fit = (
                np.mean(self.left_lines_history, axis=0)
                if len(self.left_lines_history) > 0 else None
            )
            smoothed_right_fit = (
                np.mean(self.right_lines_history, axis=0)
                if len(self.right_lines_history) > 0 else None
            )

            # Generate coordinate polylines
            left_coords = []
            right_coords = []

            if smoothed_left_fit is not None:
                left_x = np.polyval(smoothed_left_fit, y_vals)
                left_coords = [[int(x), int(y)] for x, y in zip(left_x, y_vals)]

            if smoothed_right_fit is not None:
                right_x = np.polyval(smoothed_right_fit, y_vals)
                right_coords = [[int(x), int(y)] for x, y in zip(right_x, y_vals)]

            # Check validity
            has_left = len(left_coords) > 0
            has_right = len(right_coords) > 0

            if not has_left and not has_right:
                return self._fallback_smoothed_or_empty()

            # Estimate lane center and width at bottom of frame
            img_center_x = w / 2.0
            if has_left and has_right:
                bottom_left_x = left_coords[-1][0]
                bottom_right_x = right_coords[-1][0]
                lane_width = max(50.0, float(bottom_right_x - bottom_left_x))
                lane_center_x = (bottom_left_x + bottom_right_x) / 2.0
                confidence = 0.90
            elif has_left:
                bottom_left_x = left_coords[-1][0]
                lane_width = w * 0.45
                lane_center_x = bottom_left_x + (lane_width / 2.0)
                confidence = 0.60
            else:
                bottom_right_x = right_coords[-1][0]
                lane_width = w * 0.45
                lane_center_x = bottom_right_x - (lane_width / 2.0)
                confidence = 0.60

            # Calculate departure offset
            departure_offset = lane_center_x - img_center_x
            if abs(departure_offset) <= self.departure_threshold:
                dep_status = config.LANE_STATUS_CENTERED
            elif departure_offset > self.departure_threshold:
                dep_status = config.LANE_STATUS_DEPARTING_LEFT   # Vehicle is to the left of lane center
            else:
                dep_status = config.LANE_STATUS_DEPARTING_RIGHT  # Vehicle is to the right of lane center

            # Marking type classification: multiple disconnected segments imply dashed line
            marking_left = "DASHED" if left_segments >= 3 else "SOLID"
            marking_right = "DASHED" if right_segments >= 3 else "SOLID"

            # Construct polygon of drivable lane corridor
            polygon = []
            if has_left and has_right:
                polygon = left_coords + list(reversed(right_coords))

            result = {
                "valid": True,
                "left_lane": left_coords,
                "right_lane": right_coords,
                "lane_center_x": round(lane_center_x, 1),
                "lane_width_px": round(lane_width, 1),
                "departure_status": dep_status,
                "departure_offset_px": round(departure_offset, 1),
                "marking_type_left": marking_left,
                "marking_type_right": marking_right,
                "confidence": round(confidence, 2),
                "polygon": polygon
            }

            self.last_valid_result = result
            return result

        except Exception as e:
            return self._fallback_smoothed_or_empty()

    def _fallback_smoothed_or_empty(self) -> Dict[str, Any]:
        """Returns last known smoothed result with degraded confidence, or empty."""
        if self.last_valid_result is not None:
            res = self.last_valid_result.copy()
            res["confidence"] = max(0.2, res["confidence"] * 0.8)
            return res
        return self._empty_result()

    def _empty_result(self) -> Dict[str, Any]:
        return {
            "valid": False,
            "left_lane": [],
            "right_lane": [],
            "lane_center_x": None,
            "lane_width_px": None,
            "departure_status": config.LANE_STATUS_UNKNOWN,
            "departure_offset_px": 0.0,
            "marking_type_left": "UNKNOWN",
            "marking_type_right": "UNKNOWN",
            "confidence": 0.0,
            "polygon": []
        }
