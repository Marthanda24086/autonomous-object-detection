"""
Unit Tests for Central Perception Data Contract.
Verifies bbox normalization, ground-contact point derivation, and serialization.
"""

import pytest
from src.perception.data_contract import clip_and_validate_bbox, Detection


def test_clip_and_validate_bbox_bounds():
    """Verify that coordinates outside frame boundaries are clamped."""
    # Box extending past edges: [-10, -5, 1300, 750] in a 1280x720 frame
    clipped = clip_and_validate_bbox((-10.0, -5.0, 1300.0, 750.0), frame_w=1280, frame_h=720)
    assert clipped[0] == 0.0
    assert clipped[1] == 0.0
    assert clipped[2] == 1279.0
    assert clipped[3] == 719.0


def test_clip_and_validate_bbox_inverted():
    """Verify that inverted coordinates (x2 <= x1) are repaired."""
    clipped = clip_and_validate_bbox((100.0, 100.0, 50.0, 50.0), frame_w=1280, frame_h=720)
    assert clipped[0] < clipped[2]
    assert clipped[1] < clipped[3]


def test_detection_ground_contact_point():
    """Verify ground contact point defaults to bottom-center of bounding box."""
    det = Detection(
        detection_id="det_001",
        class_id=2,
        class_name="car",
        canonical_name="car",
        super_category="road_user",
        bbox_xyxy=(100.0, 200.0, 300.0, 400.0),
        confidence=0.92,
        source_model="yolo26n.pt",
        frame_id=1,
        timestamp=0.033
    )
    # (x1 + x2) / 2 = 200.0, y2 = 400.0
    assert det.ground_contact_pt == (200.0, 400.0)

    # Test dictionary export
    d = det.to_dict()
    assert d["label"] == "car"
    assert d["confidence"] == 0.92
    assert d["bbox"] == [100.0, 200.0, 300.0, 400.0]
