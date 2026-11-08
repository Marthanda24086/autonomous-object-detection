"""
Unit tests for Video Pipeline, metadata extraction, and robust writer creation.
"""

import os
import cv2
import numpy as np
import pytest
from src.video_pipeline import (
    get_video_properties,
    resize_preserve_aspect,
    fit_frame_to_display,
    create_robust_video_writer
)


def test_resize_preserve_aspect():
    """
    Validates that resize_preserve_aspect maintains the exact aspect ratio.
    """
    img = np.zeros((1080, 1920, 3), dtype=np.uint8)

    # Downscale max dimension to 960
    resized, scale = resize_preserve_aspect(img, max_dim=960)
    assert resized.shape[1] == 960
    assert resized.shape[0] == 540
    assert scale == pytest.approx(0.5, abs=0.01)

    # If max_dim is larger than current frame, frame is untouched
    unchanged, scale_1 = resize_preserve_aspect(img, max_dim=2500)
    assert unchanged.shape == (1080, 1920, 3)
    assert scale_1 == 1.0


def test_video_properties_synthetic(tmp_path):
    """
    Creates a small synthetic video and validates get_video_properties.
    """
    test_video_path = str(tmp_path / "test_synth.mp4")
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(test_video_path, fourcc, 25.0, (320, 240))
    for _ in range(10):
        writer.write(np.zeros((240, 320, 3), dtype=np.uint8))
    writer.release()

    cap = cv2.VideoCapture(test_video_path)
    props = get_video_properties(cap)
    cap.release()

    assert props["width"] == 320
    assert props["height"] == 240
    assert props["fps"] == pytest.approx(25.0, abs=1.0)
    assert props["total_frames"] == 10
    assert props["orientation"] == "LANDSCAPE"
    assert props["aspect_ratio"] == pytest.approx(320 / 240, abs=0.01)


def test_robust_video_writer_creation(tmp_path):
    """
    Validates that create_robust_video_writer creates a valid, open VideoWriter.
    """
    out_path = str(tmp_path / "robust_output.mp4")
    writer, codec = create_robust_video_writer(out_path, fps=30.0, width=640, height=480)

    assert writer is not None
    assert writer.isOpened()
    assert codec in ("avc1", "mp4v", "XVID")

    # Write a dummy frame
    writer.write(np.zeros((480, 640, 3), dtype=np.uint8))
    writer.release()

    assert os.path.exists(out_path)
    assert os.path.getsize(out_path) > 0
