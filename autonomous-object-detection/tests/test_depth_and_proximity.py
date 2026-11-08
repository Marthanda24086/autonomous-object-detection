"""
Unit Tests for Depth Estimation and Proximity Categorization.
"""

import unittest
import numpy as np

from src.perception.depth_estimation import DepthEstimator
from src.perception.proximity_estimation import ProximityEstimator


class TestDepthAndProximity(unittest.TestCase):
    """Tests for monocular depth statistics and proximity classification."""

    def setUp(self):
        self.prox_estimator = ProximityEstimator(far_max=0.04, medium_max=0.15)

    def test_proximity_geometry_categories(self):
        """Verify FAR, MEDIUM, NEAR categorization from bounding box screen area ratio."""
        w, h = 1000, 1000
        # 1% area -> FAR
        prox_far, ratio_far = self.prox_estimator.estimate_proximity([100, 100, 200, 200], w, h)
        self.assertEqual(prox_far, "FAR")
        self.assertAlmostEqual(ratio_far, 0.01)

        # 9% area -> MEDIUM
        prox_med, ratio_med = self.prox_estimator.estimate_proximity([100, 100, 400, 400], w, h)
        self.assertEqual(prox_med, "MEDIUM")
        self.assertAlmostEqual(ratio_med, 0.09)

        # 25% area -> NEAR
        prox_near, ratio_near = self.prox_estimator.estimate_proximity([100, 100, 600, 600], w, h)
        self.assertEqual(prox_near, "NEAR")
        self.assertAlmostEqual(ratio_near, 0.25)

    def test_depth_roi_extraction(self):
        """Verify extraction of median depth from bounding box inner core."""
        depth_estimator = DepthEstimator.__new__(DepthEstimator)
        depth_estimator.depth_history = {}

        # Create synthetic depth map where object region has depth ~2.5m
        depth_map = np.ones((480, 640), dtype=np.float32) * 10.0
        depth_map[100:300, 200:400] = 2.5

        val, trend = depth_estimator.extract_object_depth(depth_map, [200, 100, 400, 300], track_id=1)
        self.assertIsNotNone(val)
        self.assertAlmostEqual(val, 2.5, delta=0.1)
        self.assertEqual(trend, "stable")

    def test_proximity_depth_promotion(self):
        """Verify that close relative depth (< 1.2) promotes an object to NEAR."""
        w, h = 1000, 1000
        # Small box (normally FAR) with close depth (0.9)
        prox, _ = self.prox_estimator.estimate_proximity([100, 100, 200, 200], w, h, depth_val=0.9)
        self.assertEqual(prox, "NEAR")


if __name__ == "__main__":
    unittest.main()
