"""
Comprehensive Regression Test Suite for ForensiRoad Accuracy & Localization Repairs.
Validates:
1. Pothole box localization & rejection of oversized margin artifacts.
2. Curved road polynomial lane fitting & single-boundary synthesis.
3. Blocked-lane passability (truck in adjacent lane vs. blocking truck).
4. Pothole advisory (CAUTION) vs physical impassability (STOP).
5. Corridor polygon key consistency & geometry representations.
6. CUDA hardware device diagnostic fallback handling.
"""

import numpy as np
import pytest
import cv2

from src.perception.road_damage_detection import RoadDamageDetector
from src.perception.lane_detection import LaneDetector
from src.perception.navigation_corridor import NavigationCorridor
from src.perception.blocked_lane_intelligence import BlockedLaneIntelligence
from src.perception.risk_assessment import RiskAssessor
from src.models_manager import ModelManager
import src.config as config


def test_pothole_localization_tight_bounds():
    """Verify that pothole detection produces tightly bounded boxes and rejects margin artifacts."""
    detector = RoadDamageDetector(model_name="nonexistent.pt")
    h, w = 720, 1280
    frame = np.full((h, w, 3), 80, dtype=np.uint8)  # Road surface

    # Draw realistic pothole cavity at center-bottom (580, 520) with r=(55, 30)
    cv2.ellipse(frame, (580, 520), (55, 30), 0, 0, 360, (15, 15, 15), -1)

    damages = detector.detect_damage(frame)
    assert len(damages) >= 1

    target = damages[0]
    bx1, by1, bx2, by2 = target["bbox"]
    bw = bx2 - bx1
    bh = by2 - by1

    # Verify tight localization (must not span hundreds of pixels down to bottom)
    assert bw < int(w * 0.25), f"Pothole width {bw} is excessively large"
    assert bh < int(h * 0.18), f"Pothole height {bh} is excessively large"
    assert by2 < h - 5, f"Pothole box touches bottom frame edge: y2={by2}"
    assert target["damage_code"] == "D40"


def test_suppress_oversized_margin_boxes():
    """Verify that dark image margins or borders touching y=H are rejected."""
    detector = RoadDamageDetector(model_name="nonexistent.pt")
    h, w = 720, 1280
    frame = np.full((h, w, 3), 90, dtype=np.uint8)

    # Draw dark curb along bottom edge
    frame[h - 40:h, :] = 10

    damages = detector.detect_damage(frame)
    # The bottom bumper/curb must not be recognized as a pothole
    potholes_at_bottom = [d for d in damages if d["bbox"][3] >= h - 2]
    assert len(potholes_at_bottom) == 0


def test_curved_road_lane_detection():
    """Verify that curved road lane boundaries are successfully extracted and fitted with polynomials."""
    lane_det = LaneDetector()
    h, w = 720, 1280
    frame = np.full((h, w, 3), 60, dtype=np.uint8)

    # Draw realistic rightward curved lane markings
    sky_h = int(h * 0.40)
    y_vals = np.linspace(sky_h, h, 60)
    for i in range(len(y_vals) - 1):
        y1, y2 = y_vals[i], y_vals[i + 1]
        norm1 = (y1 - sky_h) / float(h - sky_h)
        norm2 = (y2 - sky_h) / float(h - sky_h)
        lx1 = int(w * 0.25 + 120 * (norm1 ** 1.8))
        lx2 = int(w * 0.25 + 120 * (norm2 ** 1.8))
        rx1 = int(w * 0.75 + 120 * (norm1 ** 1.8))
        rx2 = int(w * 0.75 + 120 * (norm2 ** 1.8))
        cv2.line(frame, (lx1, int(y1)), (lx2, int(y2)), (240, 240, 240), 5)
        cv2.line(frame, (rx1, int(y1)), (rx2, int(y2)), (240, 240, 240), 5)

    res = lane_det.detect_lanes(frame)
    assert res["valid"] is True
    assert len(res["left_lane"]) >= 5
    assert len(res["right_lane"]) >= 5
    assert len(res["polygon"]) >= 4
    assert res["curvature"] in ["CURVE_RIGHT", "STRAIGHT"]


def test_single_boundary_corridor_synthesis():
    """Verify that a single visible boundary synthesizes a valid non-empty corridor polygon."""
    lane_det = LaneDetector()
    h, w = 720, 1280
    frame = np.full((h, w, 3), 60, dtype=np.uint8)

    # Draw only the left line
    cv2.line(frame, (int(w * 0.35), int(h * 0.45)), (int(w * 0.18), h), (240, 240, 240), 6)

    res = lane_det.detect_lanes(frame)
    assert res["valid"] is True
    assert len(res["left_lane"]) >= 5
    # Right lane is missing, but polygon should be synthesized
    assert len(res["polygon"]) >= 4


def test_truck_visible_but_lane_passable():
    """Verify that a large truck traveling in adjacent right lane does NOT block the ego lane."""
    intel = BlockedLaneIntelligence()
    h, w = 1080, 1920

    # Ego corridor trapezoid
    poly = np.array([
        [int(w * 0.30), h],
        [int(w * 0.44), int(h * 0.55)],
        [int(w * 0.56), int(h * 0.55)],
        [int(w * 0.70), h]
    ], dtype=np.int32)

    # Truck centered in right lane (x from 1400 to 1900)
    detections = [{
        "object_id": "truck_adj",
        "track_id": 10,
        "class_name": "truck",
        "bbox": [1400, 200, 1900, 950],
        "motion": "moving up"
    }]

    ev = intel.evaluate_lane_blockage(detections, poly, frame_width=w, frame_height=h)
    assert ev.blockage_state == "CLEAR"
    assert "truck" not in ev.blocking_classes
    assert ev.available_lateral_clearance_px > 400


def test_truck_blocking_ego_lane():
    """Verify that a stopped truck centered inside the ego lane triggers FULLY_OBSTRUCTED."""
    intel = BlockedLaneIntelligence(full_blockage_occupancy_ratio=0.50)
    h, w = 1080, 1920

    poly = np.array([
        [int(w * 0.30), h],
        [int(w * 0.44), int(h * 0.55)],
        [int(w * 0.56), int(h * 0.55)],
        [int(w * 0.70), h]
    ], dtype=np.int32)

    # Large truck stalled directly in front of vehicle at NEAR proximity
    detections = [{
        "object_id": "truck_block",
        "track_id": 11,
        "class_name": "truck",
        "bbox": [650, 500, 1250, 900],  # 600px wide in ego corridor
        "motion": "stationary",
        "proximity": "NEAR"
    }]

    ev = intel.evaluate_lane_blockage(detections, poly, frame_width=w, frame_height=h)
    assert ev.blockage_state == "FULLY_OBSTRUCTED"
    assert "truck" in ev.blocking_classes


def test_pothole_in_lane_triggers_caution_not_stop():
    """Verify that a road surface pothole triggers CAUTION advisory, not an emergency vehicle STOP."""
    risk_engine = RiskAssessor()
    h, w = 720, 1280

    corr_info = {
        "polygon": [[int(w * 0.30), h], [int(w * 0.44), int(h * 0.55)], [int(w * 0.56), int(h * 0.55)], [int(w * 0.70), h]]
    }

    damages = [{
        "damage_id": 1,
        "damage_code": "D40",
        "damage_type": "Pothole",
        "severity": "MODERATE",
        "in_corridor": True,
        "path_relation": "INSIDE_DRIVING_PATH",
        "proximity": "MEDIUM"
    }]

    intel = BlockedLaneIntelligence()
    blocked_ev = intel.evaluate_lane_blockage([], np.array(corr_info["polygon"], dtype=np.int32), w, h, road_damages=damages)

    # Roadway is physically passable
    assert blocked_ev.blockage_state == "CLEAR"

    # Risk state is CAUTION (advisory to reduce speed for roughness, not STOP)
    risk_res = risk_engine.assess_frame_risk(detections=[], road_damages=damages, blocked_lane_event=blocked_ev)
    assert risk_res["overall_status"] == config.STATUS_CAUTION
    assert "POTHOLE" in risk_res["explanation"].upper()


def test_edge_crack_classified_as_outside_path():
    """Verify that a crack at the frame margin is classified OUTSIDE_DRIVING_PATH."""
    detector = RoadDamageDetector(model_name="nonexistent.pt")
    h, w = 720, 1280

    corr_info = {
        "corridor_polygon": [[int(w * 0.35), h], [int(w * 0.45), int(h * 0.55)], [int(w * 0.55), int(h * 0.55)], [int(w * 0.65), h]]
    }

    record = detector._build_damage_record(
        idx=1,
        code="D10",
        conf=0.70,
        bbox=[int(w * 0.90), 500, int(w * 0.96), 520],
        frame_w=w,
        frame_h=h,
        drivable_mask=None,
        corridor_info=corr_info,
        is_dl=False
    )

    assert record["path_relation"] == "OUTSIDE_DRIVING_PATH"
    assert record["in_corridor"] is False


def test_navigation_corridor_key_consistency():
    """Verify that NavigationCorridor returns both 'polygon' and 'corridor_polygon'."""
    corr_mod = NavigationCorridor()
    res = corr_mod.construct_corridor(1280, 720)

    assert "polygon" in res
    assert "corridor_polygon" in res
    assert "drivable_polygon" in res
    assert res["polygon"] == res["corridor_polygon"]


def test_models_manager_cuda_diagnostic_fallback():
    """Verify ModelManager handles explicit CUDA requests gracefully when torch is CPU-only."""
    manager = ModelManager(device="cuda:0")
    # Must fall back cleanly to CPU and update hardware description without crashing
    assert manager.device == "cpu"
    assert "Fallback" in manager.hardware_desc
