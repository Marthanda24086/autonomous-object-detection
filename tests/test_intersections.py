"""
Unit Tests for Side Road and Intersection Detection Module.
"""

import numpy as np
import pytest
import cv2
from src.perception.intersection_detection import IntersectionDetector
import src.config as config


def test_intersection_detector_no_intersection():
    """Verify linear straight road has no intersection detected."""
    detector = IntersectionDetector()
    h, w = 600, 800
    drivable_mask = np.zeros((h, w), dtype=np.uint8)

    # Standard central corridor road only
    cv2.rectangle(drivable_mask, (260, 200), (540, 600), 255, -1)

    corridor = {"x_min": 240, "x_max": 560}
    res = detector.detect_intersections(
        frame=np.zeros((h, w, 3), dtype=np.uint8),
        drivable_mask=drivable_mask,
        corridor_info=corridor
    )
    assert res["detected"] is False
    assert res["intersection_type"] == config.INTERSECTION_TYPE_NONE


def test_intersection_detector_left_branch():
    """Verify side-road branching to the left is recognized."""
    detector = IntersectionDetector(min_branch_width_ratio=0.08)
    h, w = 600, 800
    drivable_mask = np.zeros((h, w), dtype=np.uint8)

    # Main corridor
    cv2.rectangle(drivable_mask, (260, 200), (540, 600), 255, -1)
    # Left road branch expanding out to x=0 between y=280 and 420
    cv2.rectangle(drivable_mask, (0, 280), (260, 420), 255, -1)

    corridor = {"x_min": 240, "x_max": 560}
    res = detector.detect_intersections(
        frame=np.zeros((h, w, 3), dtype=np.uint8),
        drivable_mask=drivable_mask,
        corridor_info=corridor
    )
    assert res["detected"] is True
    assert res["has_left_branch"] is True
    assert res["intersection_type"] == config.INTERSECTION_TYPE_LEFT_BRANCH
    assert len(res["entry_zones"]) >= 1


def test_is_vehicle_entering_from_side():
    """Verify entering vehicle detection from intersection entry zone."""
    detector = IntersectionDetector()
    intersection_info = {
        "detected": True,
        "entry_zones": [[0, 270, 240, 450]]  # Left entry zone
    }

    # Vehicle inside entry zone
    v_in = [50, 300, 150, 400]
    assert detector.is_vehicle_entering_from_side(v_in, intersection_info) is True

    # Vehicle in central lane
    v_out = [350, 450, 480, 550]
    assert detector.is_vehicle_entering_from_side(v_out, intersection_info) is False
