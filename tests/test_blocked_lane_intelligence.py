"""
Unit tests for ForensiRoad Blocked-Lane & Road Obstruction Intelligence Module.
"""

import numpy as np
import pytest
from src.perception.blocked_lane_intelligence import BlockedLaneIntelligence
from src.perception.data_contract import Detection, BlockedLaneEvent


def test_clear_lane_evaluation():
    """Verify that an empty corridor evaluates to CLEAR status."""
    intel = BlockedLaneIntelligence()
    detections = []
    poly = np.array([[300, 720], [500, 360], [700, 360], [900, 720]], dtype=np.int32)
    ev = intel.evaluate_lane_blockage(detections, poly, frame_width=1280, frame_height=720)

    assert isinstance(ev, BlockedLaneEvent)
    assert ev.blockage_state == "CLEAR"
    assert ev.is_ego_lane is True
    assert ev.available_lateral_clearance_px > 0


def test_fully_obstructed_lane():
    """Verify that a large stationary vehicle inside corridor triggers FULLY_OBSTRUCTED."""
    intel = BlockedLaneIntelligence(full_blockage_occupancy_ratio=0.40)
    # Truck centered directly in the corridor with bottom at y=650 (inside corridor)
    detections = [{
        "object_id": "truck_1",
        "track_id": 1,
        "class_name": "truck",
        "bbox": [450, 400, 750, 650],  # Width 300px (large width)
        "motion": "stationary"
    }]
    poly = np.array([[300, 720], [500, 360], [700, 360], [900, 720]], dtype=np.int32)
    ev = intel.evaluate_lane_blockage(detections, poly, frame_width=1280, frame_height=720)

    assert ev.blockage_state == "FULLY_OBSTRUCTED"
    assert "truck" in ev.blocking_classes
    assert ev.available_lateral_clearance_px >= 0


def test_partially_obstructed_lane():
    """Verify that a moderate obstacle inside corridor triggers PARTIALLY_OBSTRUCTED."""
    intel = BlockedLaneIntelligence(partial_blockage_occupancy_ratio=0.15, full_blockage_occupancy_ratio=0.70)
    # Moderate obstacle in corridor (width 100px / 460px = ~0.22, between 0.15 and 0.70)
    detections = [{
        "object_id": "ped_1",
        "track_id": 2,
        "class_name": "person",
        "bbox": [580, 500, 680, 620],  # Width 100px
        "motion": "stationary"
    }]
    poly = np.array([[300, 720], [500, 360], [700, 360], [900, 720]], dtype=np.int32)
    ev = intel.evaluate_lane_blockage(detections, poly, frame_width=1280, frame_height=720)

    assert ev.blockage_state == "PARTIALLY_OBSTRUCTED"
    assert "person" in ev.blocking_classes


def test_alternative_lane_candidates():
    """Verify detection of clear alternative lane candidates."""
    intel = BlockedLaneIntelligence()
    # No obstacle in left or right lanes
    detections = []
    poly = np.array([[400, 720], [550, 360], [730, 360], [880, 720]], dtype=np.int32)
    ev = intel.evaluate_lane_blockage(detections, poly, frame_width=1280, frame_height=720)

    assert "LEFT_LANE_CLEAR_CANDIDATE" in ev.alternative_lane_candidates
    assert "RIGHT_LANE_CLEAR_CANDIDATE" in ev.alternative_lane_candidates
