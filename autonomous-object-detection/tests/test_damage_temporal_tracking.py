"""
Unit tests for TemporalDamageTracker and Enhanced Road Damage Detection.
Validates multi-frame temporal confirmation, transient flicker suppression,
and path-relative risk classification.
"""

import numpy as np
import pytest
from src.perception.road_damage_detection import (
    TemporalDamageTracker,
    RoadDamageDetector,
    DamageTrackRecord
)


def test_temporal_tracker_transient_rejection():
    """
    Ensures that a damage detection appearing for only 1 frame is marked not confirmed,
    and requires consecutive frames (min 2 hits) to become confirmed.
    """
    tracker = TemporalDamageTracker(max_distance_px=65.0, max_missed=3)

    # Frame 1: Single detection candidate
    raw_dets = [
        {"damage_code": "D40", "bbox": [100, 100, 150, 150], "confidence": 0.75}
    ]
    res1 = tracker.update(raw_dets, frame_idx=1)
    assert len(res1) == 1
    assert res1[0]["is_confirmed"] is False, "Single-frame candidate should not be confirmed yet"

    # Frame 2: Same detection persists
    raw_dets_f2 = [
        {"damage_code": "D40", "bbox": [102, 101, 152, 151], "confidence": 0.80}
    ]
    res2 = tracker.update(raw_dets_f2, frame_idx=2)
    assert len(res2) == 1
    assert res2[0]["is_confirmed"] is True, "Candidate confirmed after 2 consecutive frames"


def test_temporal_tracker_age_out():
    """
    Ensures that stale tracks are purged after exceeding max_missed unobserved frames.
    """
    tracker = TemporalDamageTracker(max_distance_px=65.0, max_missed=2)

    raw_dets = [{"damage_code": "D40", "bbox": [100, 100, 150, 150], "confidence": 0.8}]
    tracker.update(raw_dets, frame_idx=1)
    assert len(tracker.tracks) == 1

    # Missed frame 1 (missed_frames = 1 <= 2)
    tracker.update([], frame_idx=2)
    assert len(tracker.tracks) == 1

    # Missed frame 2 (missed_frames = 2 <= 2)
    tracker.update([], frame_idx=3)
    assert len(tracker.tracks) == 1

    # Missed frame 3 (missed_frames = 3 > 2 -> purged)
    tracker.update([], frame_idx=4)
    assert len(tracker.tracks) == 0, "Track should be purged after exceeding max_missed"


def test_path_relative_classification():
    """
    Tests path classification: INSIDE_DRIVING_PATH, NEAR_DRIVING_PATH, OUTSIDE_DRIVING_PATH.
    """
    detector = RoadDamageDetector()
    corridor_info = {
        "available": True,
        "x_min": 200,
        "x_max": 450,
        "y_min": 250
    }

    # Inside corridor
    rec_inside = detector._build_damage_record(
        idx=1, code="D40", conf=0.8, bbox=[250, 300, 300, 350],
        frame_w=640, frame_h=480, drivable_mask=None, corridor_info=corridor_info, is_dl=True
    )
    assert rec_inside["path_relation"] == "INSIDE_DRIVING_PATH"

    # Outside corridor
    rec_outside = detector._build_damage_record(
        idx=2, code="D40", conf=0.8, bbox=[10, 300, 50, 350],
        frame_w=640, frame_h=480, drivable_mask=None, corridor_info=corridor_info, is_dl=True
    )
    assert rec_outside["path_relation"] == "OUTSIDE_DRIVING_PATH"
