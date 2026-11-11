"""
Unit tests for ForensiRoad Accuracy & Perception Enhancements:
- Canonical Class Ontology Resolver
- Sliced / Tiled Small Obstacle Inference & Global NMS
- Adverse Weather & Illumination Analysis (Night / Rain / Glare)
- Unified Multi-Detector Perception Fusion Engine
- Expected Calibration Error (ECE) Evaluation Metrics
"""

import numpy as np
import pytest
from src.perception.class_ontology import resolve_to_canonical, CANONICAL_CLASSES
from src.perception.sliced_inference import compute_box_iou, non_max_suppression_boxes
from src.perception.weather_robustness import analyze_illumination_and_weather, adaptive_adverse_weather_enhancement
from src.perception.detection_fusion import UnifiedPerceptionFusionEngine
from evaluation.scripts.evaluate_uncertainty import compute_expected_calibration_error


def test_class_ontology_mapping():
    """Verify that heterogeneous dataset class IDs map to canonical definitions."""
    # COCO car (ID 2) -> Canonical car (ID 1)
    res_car = resolve_to_canonical("coco", 2)
    assert res_car is not None
    assert res_car["name"] == "car"
    assert res_car["canonical_id"] == 1

    # BDD100K pedestrian -> Canonical pedestrian (ID 8)
    res_ped = resolve_to_canonical("bdd100k", "pedestrian")
    assert res_ped is not None
    assert res_ped["name"] == "pedestrian"
    assert res_ped["canonical_id"] == 8

    # RDD2022 D40 -> Canonical pothole (ID 40)
    res_pothole = resolve_to_canonical("rdd2022", "D40")
    assert res_pothole is not None
    assert res_pothole["name"] == "pothole"
    assert res_pothole["canonical_id"] == 40


def test_sliced_inference_nms_deduplication():
    """Verify that overlapping slice detections are deduplicated via NMS."""
    dets = [
        {"class_id": 1, "confidence": 0.90, "bbox": [100.0, 100.0, 200.0, 200.0]},
        {"class_id": 1, "confidence": 0.82, "bbox": [102.0, 101.0, 201.0, 199.0]}, # High overlap duplicate
        {"class_id": 1, "confidence": 0.88, "bbox": [300.0, 300.0, 400.0, 400.0]}  # Distinct separate box
    ]
    kept = non_max_suppression_boxes(dets, iou_threshold=0.45)
    assert len(kept) == 2
    assert kept[0]["confidence"] == 0.90
    assert kept[1]["confidence"] == 0.88


def test_weather_and_illumination_analysis():
    """Verify detection of nighttime low-light conditions."""
    bright_frame = np.full((100, 100, 3), 180, dtype=np.uint8)
    res_bright = analyze_illumination_and_weather(bright_frame)
    assert res_bright["is_night"] is False
    assert res_bright["condition_tag"] == "CLEAR_DAY"

    dark_frame = np.full((100, 100, 3), 30, dtype=np.uint8)
    res_dark = analyze_illumination_and_weather(dark_frame)
    assert res_dark["is_night"] is True
    assert res_dark["condition_tag"] == "NIGHT"

    # Verify enhancement triggers on dark frame
    enhanced_frame, meta = adaptive_adverse_weather_enhancement(dark_frame)
    assert meta.get("enhanced") is True
    assert np.mean(enhanced_frame) > np.mean(dark_frame)


def test_unified_perception_fusion():
    """Verify normalization and cross-head fusion of general and road hazard detections."""
    fuser = UnifiedPerceptionFusionEngine()
    gen = [{"class_id": 2, "class_name": "car", "confidence": 0.85, "bbox": [50.0, 50.0, 150.0, 150.0]}]
    dmg = [{"damage_code": "D40", "damage_type": "Pothole", "confidence": 0.78, "bbox": [200.0, 300.0, 250.0, 350.0]}]

    fused = fuser.fuse_frame_detections(gen, dmg)
    assert len(fused) == 2
    assert fused[0]["canonical_name"] == "car"
    assert fused[1]["canonical_name"] == "pothole"
    assert fused[1]["super_category"] == "road_hazard"


def test_expected_calibration_error():
    """Verify ECE and calibration computation on confidence scores."""
    # Perfectly calibrated cases
    confs = [0.9, 0.9, 0.8, 0.8, 0.5, 0.5]
    corrects = [1, 1, 1, 1, 1, 0] # 4 correct, 1 correct, 1 wrong
    ece_res = compute_expected_calibration_error(confs, corrects, n_bins=5)
    assert "ece" in ece_res
    assert "brier_score" in ece_res
    assert ece_res["total_samples"] == 6
    assert ece_res["ece"] >= 0.0


def test_detection_evaluation_metrics():
    """Verify compute_box_iou and evaluate_detection_results."""
    from evaluation.scripts.evaluate_detection import compute_box_iou, evaluate_detection_results

    # 1. Exact identical boxes -> IoU = 1.0
    boxA = [10.0, 10.0, 50.0, 50.0]
    boxB = [10.0, 10.0, 50.0, 50.0]
    assert abs(compute_box_iou(boxA, boxB) - 1.0) < 1e-4

    # 2. Non-overlapping boxes -> IoU = 0.0
    boxC = [60.0, 60.0, 100.0, 100.0]
    assert compute_box_iou(boxA, boxC) == 0.0

    # 3. Precision, Recall, and AP evaluation
    preds = [[{"bbox": [10.0, 10.0, 50.0, 50.0], "confidence": 0.95, "class_name": "car"}]]
    gts = [[{"bbox": [10.0, 10.0, 50.0, 50.0], "class_name": "car"}]]
    eval_res = evaluate_detection_results(preds, gts, iou_thresholds=[0.5])
    assert eval_res["mAP50"] == 1.0
    assert eval_res["mean_precision"] == 1.0
    assert eval_res["mean_recall"] == 1.0

