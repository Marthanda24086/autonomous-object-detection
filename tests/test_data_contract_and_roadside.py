"""
Unit tests for ForensiRoad Central Perception Data Contract and Roadside Clearance.
"""

import numpy as np
import pytest
from src.perception.data_contract import Detection, clip_and_validate_bbox, LaneBoundary, RoadDamageHazard
from src.perception.roadside_detection import RoadsideDetector


def test_clip_and_validate_bbox():
    """Verify that bounding boxes outside image frame boundaries are safely clipped and non-inverted."""
    # Negative coords and overflowing coords
    raw_box = (-15.0, -10.0, 1350.0, 800.0)
    clipped = clip_and_validate_bbox(raw_box, frame_w=1280, frame_h=720)
    assert clipped[0] == 0.0
    assert clipped[1] == 0.0
    assert clipped[2] == 1279.0
    assert clipped[3] == 719.0


def test_detection_dataclass_serialization():
    """Verify Detection dataclass instantiation, ground contact point auto-derivation, and dict export."""
    det = Detection(
        detection_id="det_101",
        class_id=2,
        class_name="car",
        canonical_name="car",
        super_category="road_user",
        bbox_xyxy=(100.0, 200.0, 300.0, 400.0),
        confidence=0.88,
        source_model="yolo26n.pt",
        frame_id=1,
        timestamp=0.033
    )
    assert det.ground_contact_pt == (200.0, 400.0)
    d_dict = det.to_dict()
    assert d_dict["object_id"] == "det_101"
    assert d_dict["class_name"] == "car"
    assert d_dict["bbox"] == [100.0, 200.0, 300.0, 400.0]


def test_roadside_lateral_clearance_and_intrusion():
    """Verify lateral clearance calculation and roadside intrusion detection."""
    detector = RoadsideDetector()
    corridor_info = {"x_min": 400, "x_max": 880, "y_min": 300}
    drivable_mask = np.zeros((720, 1280), dtype=np.uint8)
    drivable_mask[300:720, 200:1080] = 255  # Paved road

    # 1. Parked car on right shoulder intruding into corridor (crosses x_max=880)
    det_intruding = {
        "class_name": "car",
        "bbox": [860, 400, 980, 520],
        "in_corridor": False
    }
    # 2. Car fully on right roadside verge (clear of corridor)
    det_clear = {
        "class_name": "car",
        "bbox": [950, 400, 1050, 500],
        "in_corridor": False
    }

    corr_obs, roadside_obs = detector.classify_roadside_objects(
        [det_intruding, det_clear], drivable_mask, corridor_info, 1280, 720
    )

    # Intruding car should be recognized as intruding
    assert det_intruding["is_intruding"] is True
    assert det_intruding["location_category"] == "INTRUDING_ACTIVE_LANE"

    # Fully clear car on roadside
    assert det_clear["is_intruding"] is False
    assert det_clear["lateral_clearance_px"] > 50.0
