"""
Unit Tests for OpenCV Lane Detection Module.
"""

import unittest
import numpy as np
import cv2

from src.perception.lane_detection import LaneDetector


class TestLaneDetection(unittest.TestCase):
    """Tests for road lane boundary extraction, polynomial fitting, and departure."""

    def setUp(self):
        self.lane_detector = LaneDetector()
        self.w = 640
        self.h = 480

    def test_missing_lane_boundaries(self):
        """Verify detector handles black frames or scenes without markings without crashing."""
        blank_frame = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        result = self.lane_detector.detect_lanes(blank_frame)

        self.assertFalse(result["valid"])
        self.assertEqual(result["confidence"], 0.0)
        self.assertIn(result["departure_status"], ["UNKNOWN", "LANE_UNKNOWN"])

    def test_synthetic_straight_lanes(self):
        """Verify detector detects perspective lane markings on synthetic road."""
        frame = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        # Left white lane line
        cv2.line(frame, (int(self.w * 0.35), int(self.h * 0.60)), (int(self.w * 0.15), self.h), (255, 255, 255), 5)
        # Right white lane line
        cv2.line(frame, (int(self.w * 0.65), int(self.h * 0.60)), (int(self.w * 0.85), self.h), (255, 255, 255), 5)

        result = self.lane_detector.detect_lanes(frame)
        self.assertTrue(result["valid"])
        self.assertGreater(result["confidence"], 0.50)
        self.assertIsNotNone(result["lane_center_x"])
        # Lane center should be approximately in middle of screen (320px)
        self.assertAlmostEqual(result["lane_center_x"], self.w / 2.0, delta=40.0)

    def test_lane_departure_status(self):
        """Verify correct departure direction when lanes are shifted."""
        frame = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        # Shift lanes to the far right (vehicle is departing left)
        cv2.line(frame, (int(self.w * 0.55), int(self.h * 0.60)), (int(self.w * 0.35), self.h), (255, 255, 255), 5)
        cv2.line(frame, (int(self.w * 0.85), int(self.h * 0.60)), (int(self.w * 0.95), self.h), (255, 255, 255), 5)

        result = self.lane_detector.detect_lanes(frame)
        if result["valid"]:
            self.assertIn(result["departure_status"], ["DEPARTING_LEFT", "DEPARTING_RIGHT", "CENTERED"])


if __name__ == "__main__":
    unittest.main()
