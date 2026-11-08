"""
Unit Tests for Road Divider, Median, and Guardrail Detection Module.
"""

import numpy as np
import pytest
import cv2
from src.perception.road_divider_detection import RoadDividerDetector
import src.config as config


def test_divider_detector_empty_frame():
    """Verify empty frame returns empty list."""
    detector = RoadDividerDetector(model_name="nonexistent.pt")
    empty = np.zeros((0, 0, 3), dtype=np.uint8)
    res = detector.detect_dividers(empty)
    assert res == []


def test_process_mask_regions_central_median():
    """Verify central median categorization from central mask blob."""
    detector = RoadDividerDetector(model_name="nonexistent.pt")
    h, w = 600, 800
    mask = np.zeros((h, w), dtype=np.uint8)

    # Draw vertical divider in center of screen [370:430, 300:580]
    cv2.rectangle(mask, (370, 300), (430, 580), 255, -1)

    corridor = {"x_min": 240, "x_max": 560}
    items = detector._process_mask_regions(
        mask=mask,
        divider_type=config.DIVIDER_TYPE_CONCRETE,
        default_label="Concrete Divider",
        frame_w=w,
        frame_h=h,
        corridor_info=corridor,
        depth_map=None
    )

    assert len(items) == 1
    item = items[0]
    assert item["lateral_position"] == "CENTER"
    assert item["separates_traffic"] is True
    assert item["type"] == config.DIVIDER_TYPE_MEDIAN
    assert item["in_corridor"] is True


def test_process_mask_regions_guardrail():
    """Verify lateral guardrail classification."""
    detector = RoadDividerDetector(model_name="nonexistent.pt")
    h, w = 600, 800
    mask = np.zeros((h, w), dtype=np.uint8)

    # Draw guardrail on left edge [20:100, 300:580]
    cv2.rectangle(mask, (20, 300), (100, 580), 255, -1)

    corridor = {"x_min": 240, "x_max": 560}
    items = detector._process_mask_regions(
        mask=mask,
        divider_type=config.DIVIDER_TYPE_GUARDRAIL,
        default_label="Metal Guardrail",
        frame_w=w,
        frame_h=h,
        corridor_info=corridor,
        depth_map=None
    )

    assert len(items) == 1
    item = items[0]
    assert item["lateral_position"] == "LEFT"
    assert item["separates_traffic"] is False
    assert item["in_corridor"] is False
