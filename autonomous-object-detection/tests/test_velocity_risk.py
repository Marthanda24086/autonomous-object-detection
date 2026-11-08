"""
Unit tests for 2D velocity-aware risk assessment and depth memory eviction.
Validates approaching vs. receding vehicle safety assessments and track memory cleanup.
"""

import numpy as np
import pytest
import src.config as config
from src.perception.tracker import MultiObjectTracker
from src.perception.depth_estimation import DepthEstimator
from src.perception.risk_assessment import RiskAssessor


def test_tracker_computes_velocity():
    """
    Validates that MultiObjectTracker computes vx, vy, and speed.
    """
    tracker = MultiObjectTracker(motion_threshold_px=2.0)

    # Frame 1: center at (150, 150)
    dets_f1 = [
        {"class_name": "car", "bbox": [100.0, 100.0, 200.0, 200.0], "track_id": 1, "confidence": 0.9}
    ]
    tracked_f1 = tracker.update_tracks(dets_f1, frame_idx=1)
    assert tracked_f1[0]["velocity"] == (0.0, 0.0)
    assert tracked_f1[0]["speed_px"] == 0.0

    # Frame 2: Object moves right by 10 px, down by 20 px -> center at (160, 170)
    dets_f2 = [
        {"class_name": "car", "bbox": [110.0, 120.0, 210.0, 220.0], "track_id": 1, "confidence": 0.9}
    ]
    tracked_f2 = tracker.update_tracks(dets_f2, frame_idx=2)
    assert tracked_f2[0]["velocity"][0] == pytest.approx(10.0, abs=0.1)
    assert tracked_f2[0]["velocity"][1] == pytest.approx(20.0, abs=0.1)
    assert tracked_f2[0]["speed_px"] == pytest.approx(np.hypot(10.0, 20.0), abs=0.1)


def test_tracker_eviction_and_depth_purging():
    """
    Validates that purged track IDs from MultiObjectTracker are reported in
    last_evicted_ids and can be cleaned up in DepthEstimator.
    """
    tracker = MultiObjectTracker(max_missed_frames=2)
    depth_estimator = DepthEstimator()

    # Seed depth tracker with history for track_id=42
    depth_estimator.depth_history[42] = [15.0, 14.5, 14.0]

    # Track 42 appears in frame 1
    dets = [{"class_name": "car", "bbox": [100.0, 100.0, 200.0, 200.0], "track_id": 42, "confidence": 0.9}]
    tracker.update_tracks(dets, frame_idx=1)
    assert 42 in tracker.tracks

    # Frames 2, 3, 4 without track 42 -> it ages out and is evicted
    tracker.update_tracks([], frame_idx=2)
    tracker.update_tracks([], frame_idx=3)
    tracker.update_tracks([], frame_idx=4)

    assert 42 in tracker.last_evicted_ids
    assert 42 not in tracker.tracks

    # Now purge from depth estimator
    depth_estimator.purge_tracks(tracker.last_evicted_ids)
    assert 42 not in depth_estimator.depth_history, "Evicted track should be removed from depth memory"


def test_approaching_vs_receding_risk():
    """
    Validates that approaching objects have heightened risk priority compared to receding objects.
    """
    assessor = RiskAssessor()

    # Approaching vehicle in center (moving down towards camera vy > 0, motion approaching)
    approaching_det = {
        "class_name": "car",
        "bbox": [250, 250, 390, 390],
        "in_corridor": True,
        "corridor_overlap": 0.8,
        "proximity": "NEAR",
        "area_ratio": 0.08,
        "motion": "approaching",
        "velocity": (0.0, 15.0),
        "speed_px": 15.0,
        "depth_trend": "approaching"
    }

    # Receding vehicle in center (moving up away from camera vy < 0, motion receding)
    receding_det = {
        "class_name": "car",
        "bbox": [250, 250, 390, 390],
        "in_corridor": True,
        "corridor_overlap": 0.8,
        "proximity": "MEDIUM",
        "area_ratio": 0.04,
        "motion": "receding",
        "velocity": (0.0, -15.0),
        "speed_px": 15.0,
        "depth_trend": "receding"
    }

    risk_app = assessor.assess_frame_risk(detections=[approaching_det])
    risk_rec = assessor.assess_frame_risk(detections=[receding_det])

    rank_map = {config.STATUS_SAFE: 0, config.STATUS_CAUTION: 1, config.STATUS_STOP: 2}
    assert rank_map[risk_app["overall_status"]] >= rank_map[risk_rec["overall_status"]]
