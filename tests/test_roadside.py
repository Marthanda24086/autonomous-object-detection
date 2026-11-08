"""
Unit Tests for Roadside Object Classification Module.
"""

import numpy as np
import pytest
from src.perception.roadside_detection import RoadsideDetector


def test_roadside_classification():
    """Verify partitioning of in-corridor vehicle vs parked roadside vehicle."""
    detector = RoadsideDetector()
    frame_w, frame_h = 1280, 720

    corridor = {"x_min": 400, "x_max": 880}
    drivable_mask = np.zeros((frame_h, frame_w), dtype=np.uint8)
    drivable_mask[300:720, 380:900] = 255  # Drivable road

    detections = [
        # Vehicle 1: In the middle of driving corridor
        {
            "class_name": "car",
            "bbox": [550, 450, 700, 600],
            "in_corridor": True
        },
        # Vehicle 2: Parked on the right shoulder outside corridor
        {
            "class_name": "car",
            "bbox": [950, 480, 1150, 620],
            "in_corridor": False
        },
        # Object 3: Traffic sign on roadside
        {
            "class_name": "traffic light",
            "bbox": [1000, 100, 1060, 250],
            "in_corridor": False
        }
    ]

    corridor_objs, roadside_objs = detector.classify_roadside_objects(
        detections=detections,
        drivable_mask=drivable_mask,
        corridor_info=corridor,
        frame_width=frame_w,
        frame_height=frame_h
    )

    assert len(corridor_objs) == 1
    assert corridor_objs[0]["lateral_side"] == "IN_CORRIDOR"
    assert corridor_objs[0]["is_roadside"] is False

    assert len(roadside_objs) == 2
    assert any(o["lateral_side"] == "RIGHT_ROADSIDE" for o in roadside_objs)
