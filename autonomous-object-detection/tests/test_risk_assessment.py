"""
Legacy Unit Tests for Risk Assessment Module.
"""

import unittest
import src.config as config
from src.risk_assessment import (
    estimate_relative_proximity,
    is_in_navigation_corridor,
    evaluate_object_risk,
    assess_navigation_risk
)


class TestRiskAssessment(unittest.TestCase):
    """Test suite for backward-compatible risk assessment wrappers."""

    def setUp(self):
        self.frame_w = 1000
        self.frame_h = 1000

    def test_proximity_far(self):
        bbox = [100.0, 100.0, 200.0, 200.0]
        proximity, ratio = estimate_relative_proximity(bbox, self.frame_w, self.frame_h)
        self.assertEqual(proximity, "FAR")
        self.assertEqual(ratio, 0.01)

    def test_proximity_medium(self):
        bbox = [100.0, 100.0, 400.0, 400.0]
        proximity, ratio = estimate_relative_proximity(bbox, self.frame_w, self.frame_h)
        self.assertEqual(proximity, "MEDIUM")
        self.assertEqual(ratio, 0.09)

    def test_proximity_near(self):
        bbox = [100.0, 100.0, 600.0, 600.0]
        proximity, ratio = estimate_relative_proximity(bbox, self.frame_w, self.frame_h)
        self.assertEqual(proximity, "NEAR")
        self.assertEqual(ratio, 0.25)

    def test_navigation_corridor_inside(self):
        bbox = [450.0, 500.0, 550.0, 700.0]
        inside = is_in_navigation_corridor(bbox, self.frame_w, self.frame_h)
        self.assertTrue(inside)

    def test_navigation_corridor_outside(self):
        bbox = [50.0, 500.0, 200.0, 700.0]
        inside = is_in_navigation_corridor(bbox, self.frame_w, self.frame_h)
        self.assertFalse(inside)

    def test_object_risk_stop_decision(self):
        risk = evaluate_object_risk("person", proximity="NEAR", in_corridor=True)
        self.assertEqual(risk, config.STATUS_STOP)

    def test_object_risk_safe_decision(self):
        risk = evaluate_object_risk("bicycle", proximity="FAR", in_corridor=False)
        self.assertEqual(risk, config.STATUS_SAFE)


if __name__ == "__main__":
    unittest.main()
