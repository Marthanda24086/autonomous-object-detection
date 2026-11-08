"""
Unit Tests for Traffic Light and Sign Recognition Module.
"""

import numpy as np
import pytest
from src.perception.traffic_recognition import TrafficRecognizer
import src.config as config


def test_traffic_recognizer_init():
    """Verify initialization and default state."""
    rec = TrafficRecognizer(smoothing_window=3)
    assert rec.smoothing_window == 3
    assert isinstance(rec.tl_history, dict)


def test_classify_empty_or_small_frame():
    """Verify empty frame or tiny bounding box results in UNKNOWN."""
    rec = TrafficRecognizer()
    empty = np.zeros((0, 0, 3), dtype=np.uint8)
    res = rec.classify_traffic_light(empty, [0, 0, 10, 10])
    assert res["state"] == config.TL_COLOR_UNKNOWN

    # Extremely small crop (below MIN_TL_WIDTH / MIN_TL_HEIGHT)
    frame = np.zeros((100, 100, 3), dtype=np.uint8)
    res_small = rec.classify_traffic_light(frame, [10, 10, 15, 18])
    assert res_small["state"] == config.TL_COLOR_UNKNOWN


def test_classify_synthetic_red_light():
    """Verify classification of synthetic red traffic light crop."""
    rec = TrafficRecognizer(smoothing_window=1)
    frame = np.zeros((200, 200, 3), dtype=np.uint8)

    # Draw synthetic red light at top of box [50, 50, 100, 150] (w=50, h=100)
    # Red in BGR is (0, 0, 255)
    frame[55:85, 60:90] = (0, 0, 255)

    res = rec.classify_traffic_light(frame, [50, 50, 100, 150], track_id=1)
    assert res["state"] == config.TL_COLOR_RED
    assert res["confidence"] > 0.0


def test_classify_synthetic_green_light():
    """Verify classification of synthetic green traffic light crop."""
    rec = TrafficRecognizer(smoothing_window=1)
    frame = np.zeros((200, 200, 3), dtype=np.uint8)

    # Draw synthetic green light at bottom of box [50, 50, 100, 150]
    # Green in BGR is (0, 255, 0)
    frame[115:145, 60:90] = (0, 255, 0)

    res = rec.classify_traffic_light(frame, [50, 50, 100, 150], track_id=2)
    assert res["state"] == config.TL_COLOR_GREEN
    assert res["confidence"] > 0.0


def test_process_traffic_elements_integration():
    """Verify integration tagging on detection dictionaries."""
    rec = TrafficRecognizer()
    frame = np.zeros((200, 200, 3), dtype=np.uint8)
    # Green light at bottom
    frame[115:145, 60:90] = (0, 255, 0)

    detections = [
        {
            "class_name": "traffic light",
            "bbox": [50, 50, 100, 150],
            "track_id": 10
        },
        {
            "class_name": "stop sign",
            "bbox": [10, 10, 40, 40]
        },
        {
            "class_name": "car",
            "bbox": [20, 20, 80, 80]
        }
    ]

    updated = rec.process_traffic_elements(frame, detections)
    assert "traffic_light_state" in updated[0]
    assert updated[1].get("traffic_sign_type") == "STOP SIGN"
    assert "traffic_light_state" not in updated[2]
