"""
Unit Tests for Navigation Corridor and Explainable Collision Risk Assessment.
"""

import unittest
import src.config as config
from src.perception.navigation_corridor import NavigationCorridor
from src.perception.risk_assessment import RiskAssessor


class TestNavigationAndRisk(unittest.TestCase):
    """Tests for adaptive corridors, corridor overlap, and safety decisions."""

    def setUp(self):
        self.corridor = NavigationCorridor()
        self.risk_assessor = RiskAssessor(hysteresis_frames=2)
        self.w = 1000
        self.h = 1000

    def test_corridor_geometric_fallback(self):
        """Verify corridor falls back to central rectangle when lane info is missing."""
        corr_info = self.corridor.construct_corridor(self.w, self.h, lane_info=None)
        self.assertEqual(corr_info["source"], "fallback_central")
        self.assertEqual(len(corr_info["polygon"]), 4)

    def test_corridor_adaptive_lanes(self):
        """Verify corridor uses lane boundary polygon when lane detection is valid."""
        mock_lanes = {
            "valid": True,
            "polygon": [[300, 400], [700, 400], [800, 1000], [200, 1000]],
            "left_lane": [[300, 400], [200, 1000]],
            "right_lane": [[700, 400], [800, 1000]]
        }
        corr_info = self.corridor.construct_corridor(self.w, self.h, lane_info=mock_lanes)
        self.assertEqual(corr_info["source"], "adaptive_lanes")
        self.assertEqual(len(corr_info["polygon"]), 4)

    def test_obstacle_corridor_intersection(self):
        """Verify detection inside vs outside corridor polygon."""
        corr_info = self.corridor.construct_corridor(self.w, self.h, lane_info=None)
        # Inside center: x=[450, 550], y=[500, 700]
        in_corr, _ = self.corridor.check_obstacle_occupancy([450, 500, 550, 700], corr_info, self.w, self.h)
        self.assertTrue(in_corr)

        # Outside (left lane): x=[50, 150]
        out_corr, _ = self.corridor.check_obstacle_occupancy([50, 500, 150, 700], corr_info, self.w, self.h)
        self.assertFalse(out_corr)

    def test_risk_stop_for_pedestrian_in_corridor(self):
        """Rule: Pedestrian in corridor at NEAR or MEDIUM proximity -> STOP."""
        dets = [{
            "class_name": "person",
            "proximity": "NEAR",
            "in_corridor": True,
            "motion": "stationary",
            "depth_trend": "stable"
        }]
        res = self.risk_assessor.assess_frame_risk(dets)
        self.assertEqual(res["overall_status"], config.STATUS_STOP)
        self.assertTrue("person" in res["explanation"].lower() or "pedestrian" in res["explanation"].lower())

    def test_risk_caution_for_side_approaching_vehicle(self):
        """Rule: Vehicle approaching corridor from side -> CAUTION."""
        dets = [{
            "class_name": "car",
            "proximity": "MEDIUM",
            "in_corridor": False,
            "motion": "moving right (approaching)",
            "depth_trend": "approaching"
        }]
        res = self.risk_assessor.assess_frame_risk(dets)
        self.assertEqual(res["overall_status"], config.STATUS_CAUTION)

    def test_traffic_light_red_override(self):
        """Rule: RED traffic light forces overall status to STOP."""
        res = self.risk_assessor.assess_frame_risk(detections=[], traffic_light_state=config.TL_COLOR_RED)
        self.assertEqual(res["overall_status"], config.STATUS_STOP)
        self.assertIn("RED Traffic Light", res["explanation"])

    def test_safety_hysteresis(self):
        """Verify system does not instantly drop from STOP to SAFE without consecutive clear frames."""
        assessor = RiskAssessor(hysteresis_frames=3)

        # Frame 1: Critical hazard -> STOP
        assessor.assess_frame_risk([{
            "class_name": "car",
            "proximity": "NEAR",
            "in_corridor": True,
            "motion": "stationary",
            "depth_trend": "stable"
        }])
        self.assertEqual(assessor.current_system_status, config.STATUS_STOP)

        # Frame 2: Path suddenly clear (1st safe frame) -> Maintains cautious/hold status
        res2 = assessor.assess_frame_risk([])
        self.assertEqual(res2["overall_status"], config.STATUS_STOP)

        # Frame 3 & 4: Clear -> Transitions to SAFE
        assessor.assess_frame_risk([])
        res4 = assessor.assess_frame_risk([])
        self.assertEqual(res4["overall_status"], config.STATUS_SAFE)


if __name__ == "__main__":
    unittest.main()
