import pytest
from pathlib import Path
from scripts.validate_media import inspect_media

def test_inspect_media_image():
    res = inspect_media("data/images/test.jpg")
    assert res["readable"] is True
    assert res["width"] == 1280
    assert res["height"] == 720
    assert res["aspect_ratio"] == 1.778
    assert res["category"] == "LANDSCAPE"

def test_inspect_media_video():
    res = inspect_media("data/videos/sample3.mp4")
    assert res["readable"] is True
    assert res["width"] == 1920
    assert res["height"] == 1080
    assert res["aspect_ratio"] == 1.778
    assert res["fps"] > 0
    assert res["frames"] > 0

def test_inspect_media_nonexistent():
    res = inspect_media("data/nonexistent_file.xyz")
    assert res["readable"] is False
