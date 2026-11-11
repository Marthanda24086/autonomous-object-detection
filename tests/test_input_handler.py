"""
Unit Tests for Universal Input Handler.
"""

import os
import pytest
from src.input_handler import InputHandler, SourceKind, IMAGE_EXTENSIONS, VIDEO_EXTENSIONS
import src.config as config


def test_supported_extensions_defined():
    """Verify common extensions are recognized."""
    assert ".jpg" in IMAGE_EXTENSIONS
    assert ".png" in IMAGE_EXTENSIONS
    assert ".webp" in IMAGE_EXTENSIONS
    assert ".heic" in IMAGE_EXTENSIONS
    assert ".heif" in IMAGE_EXTENSIONS
    assert ".tiff" in IMAGE_EXTENSIONS
    assert ".mp4" in VIDEO_EXTENSIONS
    assert ".mkv" in VIDEO_EXTENSIONS
    assert ".mov" in VIDEO_EXTENSIONS
    assert ".avi" in VIDEO_EXTENSIONS


def test_resolve_webcam():
    """Verify webcam string parsing."""
    kind, val, desc = InputHandler.resolve("0")
    assert kind == SourceKind.WEBCAM
    assert val == 0

    kind2, val2, _ = InputHandler.resolve("2")
    assert kind2 == SourceKind.WEBCAM
    assert val2 == 2


def test_resolve_stream():
    """Verify RTSP and HTTP stream detection."""
    kind, val, desc = InputHandler.resolve("rtsp://192.168.1.100:554/live")
    assert kind == SourceKind.STREAM
    assert val == "rtsp://192.168.1.100:554/live"

    kind_http, _, _ = InputHandler.resolve("http://example.com/video.m3u8")
    assert kind_http == SourceKind.STREAM


def test_resolve_existing_image():
    """Verify single existing image file resolution."""
    test_img = os.path.join(config.DATA_DIR, "images", "test.jpg")
    if os.path.exists(test_img):
        kind, val, desc = InputHandler.resolve(test_img)
        assert kind == SourceKind.IMAGE
        assert os.path.isabs(val)
        assert "test.jpg" in desc


def test_resolve_existing_video():
    """Verify single existing video file resolution."""
    test_vid = os.path.join(config.DATA_DIR, "videos", "sample.mp4")
    if os.path.exists(test_vid):
        kind, val, desc = InputHandler.resolve(test_vid)
        assert kind == SourceKind.VIDEO
        assert os.path.isabs(val)


def test_resolve_directory():
    """Verify folder auto-scan mode."""
    images_dir = os.path.join(config.DATA_DIR, "images")
    if os.path.exists(images_dir):
        kind, files, desc = InputHandler.resolve(images_dir)
        assert kind in (SourceKind.BATCH_IMAGES, SourceKind.BATCH_MIXED)
        assert isinstance(files, list)
        assert len(files) >= 1


def test_suggested_output_path():
    """Verify output path derivation preserves proper extension."""
    out_img = InputHandler.get_suggested_output_path("test_photo.png", "results/demo_output")
    assert out_img.endswith("test_photo_annotated.jpg")

    out_vid = InputHandler.get_suggested_output_path("highway_drive.avi", "results/demo_output")
    assert out_vid.endswith("highway_drive_annotated.mp4")
