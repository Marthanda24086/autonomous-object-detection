"""
Unit Tests for Multi-Object Tracking and Motion Estimation.
"""

import unittest
from src.perception.tracker import MultiObjectTracker


class TestTrackingAndMotion(unittest.TestCase):
    """Tests for tracking lifecycle, centroid displacement, and motion vector estimation."""

    def setUp(self):
        self.tracker = MultiObjectTracker(max_history=10, max_missed_frames=3, motion_threshold_px=5.0)

    def test_new_track_initialization(self):
        """Verify new detections initialize persistent tracking records."""
        dets = [{"bbox": [100.0, 100.0, 200.0, 200.0], "track_id": 1}]
        updated = self.tracker.update_tracks(dets, frame_idx=1)

        self.assertEqual(len(updated), 1)
        self.assertEqual(updated[0]["track_age"], 1)
        self.assertEqual(updated[0]["motion"], "stationary")
        self.assertIn(1, self.tracker.tracks)

    def test_motion_right_direction(self):
        """Verify displacement to the right is correctly classified."""
        # Frame 1: center at (150, 150)
        dets1 = [{"bbox": [100.0, 100.0, 200.0, 200.0], "track_id": 1}]
        self.tracker.update_tracks(dets1, frame_idx=1)

        # Frame 2: moved 30 pixels right -> center at (180, 150)
        dets2 = [{"bbox": [130.0, 100.0, 230.0, 200.0], "track_id": 1}]
        updated2 = self.tracker.update_tracks(dets2, frame_idx=2)

        self.assertEqual(updated2[0]["track_age"], 2)
        self.assertEqual(updated2[0]["motion"], "moving right")
        self.assertIn("predicted_trajectory", updated2[0])
        self.assertEqual(len(updated2[0]["predicted_trajectory"]), 3)
        # Predicted x coordinates should advance to the right (vx > 0)
        p1, p2, p3 = updated2[0]["predicted_trajectory"]
        self.assertGreater(p2[0], p1[0])

    def test_approaching_scale_growth(self):
        """Verify rapid bbox size growth triggers approaching status."""
        # Frame 1: 50x50 = 2500 area
        dets1 = [{"bbox": [100.0, 100.0, 150.0, 150.0], "track_id": 2}]
        self.tracker.update_tracks(dets1, frame_idx=1)

        # Frame 2: 100x100 = 10000 area (4x area growth)
        dets2 = [{"bbox": [75.0, 75.0, 175.0, 175.0], "track_id": 2}]
        updated2 = self.tracker.update_tracks(dets2, frame_idx=2)

        self.assertIn("approaching", updated2[0]["motion"])

    def test_stale_track_purging(self):
        """Verify tracks that vanish are purged after max_missed_frames."""
        dets = [{"bbox": [100.0, 100.0, 200.0, 200.0], "track_id": 3}]
        self.tracker.update_tracks(dets, frame_idx=1)
        self.assertIn(3, self.tracker.tracks)

        # 4 consecutive frames without track_id 3
        for f in range(2, 6):
            self.tracker.update_tracks([], frame_idx=f)

        self.assertNotIn(3, self.tracker.tracks)


if __name__ == "__main__":
    unittest.main()
