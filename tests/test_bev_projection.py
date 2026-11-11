"""
Unit Tests for Bird's-Eye-View (BEV) Top-Down Inverse Perspective Mapping Module.
"""

import numpy as np
import pytest
from src.perception.bev_projection import BirdEyeViewProjector


def test_bev_initialization():
    """Verify BEV projector initializes with expected dimensions."""
    projector = BirdEyeViewProjector(bev_width=220, bev_height=260, max_distance_m=50.0)
    assert projector.bev_w == 220
    assert projector.bev_h == 260
    assert projector.ego_x == 110
    assert projector.ego_y == 245


def test_bev_longitudinal_ordering():
    """Verify that camera points near the bottom map close to ego vehicle (high y),
    while camera points near the horizon map far forward (low y)."""
    projector = BirdEyeViewProjector(bev_width=200, bev_height=240)
    frame_w, frame_h = 1280, 720

    # Near point (near bottom of screen, y=700)
    near_bx, near_by = projector.project_perspective_to_bev(640, 700, frame_w, frame_h)
    # Far point (near horizon, y=350)
    far_bx, far_by = projector.project_perspective_to_bev(640, 350, frame_w, frame_h)

    # In top-down display, near is at bottom (higher y), far is at top (lower y)
    assert near_by > far_by
    # Symmetrically centered objects stay centered laterally
    assert abs(near_bx - projector.ego_x) <= 2
    assert abs(far_bx - projector.ego_x) <= 2


def test_bev_lateral_ordering():
    """Verify that objects to the left/right of center map to the left/right in BEV."""
    projector = BirdEyeViewProjector(bev_width=200, bev_height=240)
    frame_w, frame_h = 1280, 720

    # Object on left side (x=200, y=600)
    left_bx, left_by = projector.project_perspective_to_bev(200, 600, frame_w, frame_h)
    # Object on right side (x=1080, y=600)
    right_bx, right_by = projector.project_perspective_to_bev(1080, 600, frame_w, frame_h)

    assert left_bx < projector.ego_x
    assert right_bx > projector.ego_x


def test_bev_canvas_rendering():
    """Verify rendering of the full BEV radar canvas with obstacles and lanes."""
    projector = BirdEyeViewProjector(bev_width=220, bev_height=260)
    frame_w, frame_h = 1920, 1080

    detections = [
        {"class_name": "car", "bbox": [800, 700, 1000, 900], "risk": "CAUTION", "vx": 0.5, "vy": -2.0},
        {"class_name": "person", "bbox": [500, 600, 560, 750], "risk": "CRITICAL", "vx": -1.0, "vy": 0.0}
    ]
    lane_info = {
        "valid": True,
        "left_lane": [[400, 1000], [550, 700], [700, 500]],
        "right_lane": [[1500, 1000], [1350, 700], [1200, 500]]
    }
    road_damages = [
        {"bbox": [900, 800, 960, 840], "damage_type": "Pothole"}
    ]

    canvas = projector.render_bev_canvas(
        frame_w=frame_w,
        frame_h=frame_h,
        detections=detections,
        lane_info=lane_info,
        road_damages=road_damages
    )

    assert isinstance(canvas, np.ndarray)
    assert canvas.shape == (260, 220, 3)
    assert canvas.dtype == np.uint8
    # Non-zero rendered pixels (radar rings, ego marker, etc.)
    assert np.count_nonzero(canvas) > 500
