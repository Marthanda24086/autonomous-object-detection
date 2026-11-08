"""
Unit Tests for Pothole and Road Damage Perception Module.
"""

import numpy as np
import pytest
import cv2
from src.perception.road_damage_detection import RoadDamageDetector


def test_road_damage_detector_init():
    """Verify initialization and model status flag."""
    detector = RoadDamageDetector(model_name="nonexistent.pt")
    assert detector.is_custom_model_active is False
    assert detector.conf_threshold == 0.30


def test_cv_cavity_detection_synthetic_pothole():
    """Verify CV cavity extractor detects synthetic pothole on road surface."""
    detector = RoadDamageDetector(model_name="nonexistent.pt")
    h, w = 600, 800
    frame = np.full((h, w, 3), 110, dtype=np.uint8)  # Asphalt gray

    # Draw localized dark pothole cavity on road [360, 420]
    cv2.circle(frame, (400, 420), 30, (25, 25, 25), -1)

    drivable_mask = np.zeros((h, w), dtype=np.uint8)
    cv2.rectangle(drivable_mask, (200, 300), (600, 600), 255, -1)

    corridor = {"x_min": 240, "x_max": 560, "y_min": 240}
    damages = detector.detect_damage(frame, drivable_mask=drivable_mask, corridor_info=corridor)

    assert len(damages) >= 1
    found_pothole = any(d["damage_code"] == "D40" for d in damages)
    assert found_pothole is True

    target = next(d for d in damages if d["damage_code"] == "D40")
    assert target["in_corridor"] is True
    assert target["in_drivable_road"] is True
    assert target["proximity"] in ["NEAR", "MEDIUM", "FAR"]
