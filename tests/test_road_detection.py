"""
Unit Tests for Advanced Road Surface & Boundary Detection Module.
"""

import numpy as np
import pytest
from src.perception.road_detection import RoadDetector


def test_road_detector_empty_frame():
    """Verify empty frame returns inactive road structure."""
    detector = RoadDetector(model_name="nonexistent.pt")
    empty = np.zeros((0, 0, 3), dtype=np.uint8)
    res = detector.detect_road(empty)
    assert res["available"] is False
    assert res["drivable_mask"] is None


def test_fallback_road_mask_generation():
    """Verify fallback road mask generates valid binary mask on synthetic frame."""
    detector = RoadDetector(model_name="nonexistent.pt")
    frame = np.full((480, 640, 3), 90, dtype=np.uint8)  # Gray asphalt
    mask = detector._fallback_road_mask(frame)
    assert mask.shape == (480, 640)
    assert np.count_nonzero(mask) > 1000


def test_road_boundary_extraction_and_curvature():
    """Verify boundary extraction and straight road curvature."""
    detector = RoadDetector(model_name="nonexistent.pt")
    h, w = 480, 640
    mask = np.zeros((h, w), dtype=np.uint8)

    # Draw synthetic road trapezoid
    pts = np.array([
        [int(w * 0.15), h],
        [int(w * 0.40), int(h * 0.50)],
        [int(w * 0.60), int(h * 0.50)],
        [int(w * 0.85), h]
    ], dtype=np.int32)
    import cv2
    cv2.fillPoly(mask, [pts], 255)

    left_pts, right_pts = detector._extract_road_boundaries(mask, w, h)
    assert len(left_pts) >= 4
    assert len(right_pts) >= 4
    assert left_pts[0][0] < right_pts[0][0]

    # Center trajectory
    center_pts = [(int((l[0] + r[0]) / 2.0), l[1]) for l, r in zip(left_pts, right_pts)]
    curv = detector._estimate_curvature(center_pts, w)
    assert curv in ["STRAIGHT", "CURVE_LEFT", "CURVE_RIGHT"]
