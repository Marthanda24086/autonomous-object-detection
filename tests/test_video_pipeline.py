"""
Unit Tests for Video Pipeline and Geometry Transformation Utility.
"""

import numpy as np
import pytest
from src.video_pipeline import (
    letterbox_frame,
    restore_coordinates,
    transform_detection_boxes,
    resize_preserve_aspect,
    fit_frame_to_display,
    FrameTransformationMeta
)


def test_letterbox_frame_landscape():
    """Verify letterboxing preserves aspect ratio and adds expected padding on landscape."""
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    letterboxed, meta = letterbox_frame(frame, target_size=640)

    assert letterboxed.shape == (640, 640, 3)
    assert meta.orig_w == 1280
    assert meta.orig_h == 720
    assert meta.target_w == 640
    assert meta.target_h == 640
    assert meta.scale == 640.0 / 1280.0  # 0.5
    assert meta.pad_x == 0
    assert meta.pad_y == int((640 - 720 * 0.5) / 2)  # 140


def test_letterbox_frame_portrait():
    """Verify letterboxing handles vertical/portrait videos without stretching."""
    frame = np.zeros((1920, 1080, 3), dtype=np.uint8)
    letterboxed, meta = letterbox_frame(frame, target_size=640)

    assert letterboxed.shape == (640, 640, 3)
    assert meta.orig_w == 1080
    assert meta.orig_h == 1920
    assert meta.scale == 640.0 / 1920.0
    assert meta.pad_y == 0
    assert meta.pad_x > 0  # Horizontal padding on sides


def test_restore_coordinates_roundtrip():
    """Verify points map back to exact original frame coordinates."""
    frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
    _, meta = letterbox_frame(frame, target_size=640)

    # Test point in center of original frame (960, 540)
    pt_orig = (960.0, 540.0)
    # Forward map:
    pt_letterbox = (pt_orig[0] * meta.scale + meta.pad_x, pt_orig[1] * meta.scale + meta.pad_y)

    # Inverse map:
    restored_x, restored_y = restore_coordinates(pt_letterbox, meta)
    assert abs(restored_x - pt_orig[0]) < 1.0
    assert abs(restored_y - pt_orig[1]) < 1.0


def test_transform_detection_boxes():
    """Verify batch bounding box transformation."""
    meta = FrameTransformationMeta(
        orig_w=1920, orig_h=1080, target_w=640, target_h=640,
        scale=0.333333, pad_x=0, pad_y=140
    )
    boxes = [[100, 200, 200, 300]]
    transformed = transform_detection_boxes(boxes, meta)
    assert len(transformed) == 1
    tbox = transformed[0]
    assert tbox[0] > 0
    assert tbox[1] >= 0
    assert tbox[2] > tbox[0]
    assert tbox[3] > tbox[1]


def test_fit_frame_to_display():
    """Verify display frame fits screen limits while maintaining exact aspect ratio."""
    frame_4k = np.zeros((2160, 3840, 3), dtype=np.uint8)
    disp, scale = fit_frame_to_display(frame_4k, max_display_w=1440, max_display_h=810)

    assert disp.shape[1] <= 1440
    assert disp.shape[0] <= 810
    # Aspect ratio must match 3840 / 2160 = 1.7777...
    orig_ar = 3840.0 / 2160.0
    disp_ar = float(disp.shape[1]) / float(disp.shape[0])
    assert abs(orig_ar - disp_ar) < 0.02


def test_read_image_robust(tmp_path):
    """Verify robust image loader loads image and handles missing/invalid files."""
    from src.video_pipeline import read_image_robust
    import shutil
    import cv2

    # 1. Existing valid image
    img = read_image_robust("data/images/test.jpg")
    assert img is not None
    assert img.ndim == 3
    assert img.shape[2] == 3

    # 2. Non-existent file returns None without raising exception
    assert read_image_robust("non_existent_file.xyz") is None
    assert read_image_robust("") is None

    # 3. Unicode path support
    temp_ascii = str(tmp_path / "temp.jpg")
    cv2.imwrite(temp_ascii, img)
    unicode_img_path = str(tmp_path / "дорога_test.jpg")
    shutil.copy(temp_ascii, unicode_img_path)
    loaded_unicode = read_image_robust(unicode_img_path)
    assert loaded_unicode is not None
    assert loaded_unicode.shape == img.shape

