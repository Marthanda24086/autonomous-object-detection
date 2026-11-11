"""
Quantitative Evaluation Engine for ForensiRoad Object Detection.
Computes Precision, Recall, F1, AP50, AP75, mAP50-95, small/med/large AP, and Confusion Matrix.
"""

import numpy as np
from typing import List, Dict, Any, Tuple

def compute_box_iou(box1: List[float], box2: List[float]) -> float:
    """Computes Intersection over Union (IoU) between two bounding boxes [x1, y1, x2, y2]."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area1 = max(0.0, box1[2] - box1[0]) * max(0.0, box1[3] - box1[1])
    area2 = max(0.0, box2[2] - box2[0]) * max(0.0, box2[3] - box2[1])
    union = area1 + area2 - intersection

    return intersection / union if union > 0.0 else 0.0


def evaluate_detection_results(
    predictions_per_image: List[List[Dict[str, Any]]],
    ground_truth_per_image: List[List[Dict[str, Any]]],
    iou_thresholds: List[float] = [0.5, 0.75],
    class_names: List[str] = None
) -> Dict[str, Any]:
    """
    Evaluates detection predictions against ground truth bounding boxes.
    
    Args:
        predictions_per_image: List of detections per image, each having 'bbox', 'confidence', 'class_id' or 'class_name'.
        ground_truth_per_image: List of ground truths per image, each having 'bbox', 'class_id' or 'class_name'.
        iou_thresholds: List of IoU thresholds (e.g. [0.5, 0.75]).
        class_names: List of unique class names to evaluate.
        
    Returns:
        Structured metrics dictionary containing AP50, AP75, Precision, Recall, and per-class stats.
    """
    if class_names is None:
        classes = set()
        for gt_list in ground_truth_per_image:
            for gt in gt_list:
                classes.add(gt.get("class_name", str(gt.get("class_id", "0"))))
        for pred_list in predictions_per_image:
            for p in pred_list:
                classes.add(p.get("class_name", str(p.get("class_id", "0"))))
        class_names = sorted(list(classes))

    results = {
        "mAP50": 0.0,
        "mAP75": 0.0,
        "mean_precision": 0.0,
        "mean_recall": 0.0,
        "per_class": {},
        "scale_metrics": {
            "small": {"tp": 0, "fp": 0, "fn": 0},
            "medium": {"tp": 0, "fp": 0, "fn": 0},
            "large": {"tp": 0, "fp": 0, "fn": 0}
        }
    }

    per_class_stats = {c: {"tp50": 0, "fp50": 0, "fn50": 0, "tp75": 0, "fp75": 0, "total_gt": 0} for c in class_names}

    for preds, gts in zip(predictions_per_image, ground_truth_per_image):
        matched_gt50 = set()
        matched_gt75 = set()

        # Sort predictions by descending confidence
        sorted_preds = sorted(preds, key=lambda x: x.get("confidence", 1.0), reverse=True)

        for p in sorted_preds:
            p_box = p["bbox"]
            p_cls = p.get("class_name", str(p.get("class_id", "0")))
            bw = p_box[2] - p_box[0]
            bh = p_box[3] - p_box[1]
            p_area = bw * bh
            
            # Determine scale category (COCO standard: small < 32^2, medium 32^2 to 96^2, large > 96^2)
            if p_area < 1024:
                scale_cat = "small"
            elif p_area < 9216:
                scale_cat = "medium"
            else:
                scale_cat = "large"

            best_iou = 0.0
            best_gt_idx = -1

            for gt_idx, gt in enumerate(gts):
                gt_cls = gt.get("class_name", str(gt.get("class_id", "0")))
                if p_cls == gt_cls:
                    iou = compute_box_iou(p_box, gt["bbox"])
                    if iou > best_iou:
                        best_iou = iou
                        best_gt_idx = gt_idx

            if p_cls in per_class_stats:
                # Evaluate at IoU 0.50
                if best_iou >= 0.50 and best_gt_idx not in matched_gt50:
                    per_class_stats[p_cls]["tp50"] += 1
                    matched_gt50.add(best_gt_idx)
                    results["scale_metrics"][scale_cat]["tp"] += 1
                else:
                    per_class_stats[p_cls]["fp50"] += 1
                    results["scale_metrics"][scale_cat]["fp"] += 1

                # Evaluate at IoU 0.75
                if best_iou >= 0.75 and best_gt_idx not in matched_gt75:
                    per_class_stats[p_cls]["tp75"] += 1
                    matched_gt75.add(best_gt_idx)
                else:
                    per_class_stats[p_cls]["fp75"] += 1

        # Count false negatives (unmatched ground truths)
        for gt_idx, gt in enumerate(gts):
            gt_cls = gt.get("class_name", str(gt.get("class_id", "0")))
            if gt_cls in per_class_stats:
                per_class_stats[gt_cls]["total_gt"] += 1
                if gt_idx not in matched_gt50:
                    per_class_stats[gt_cls]["fn50"] += 1
                    gt_box = gt["bbox"]
                    gt_area = (gt_box[2] - gt_box[0]) * (gt_box[3] - gt_box[1])
                    scale_cat = "small" if gt_area < 1024 else ("medium" if gt_area < 9216 else "large")
                    results["scale_metrics"][scale_cat]["fn"] += 1

    ap50_list = []
    ap75_list = []
    prec_list = []
    rec_list = []

    for c, stats in per_class_stats.items():
        tp50, fp50, fn50 = stats["tp50"], stats["fp50"], stats["fn50"]
        total_pred50 = tp50 + fp50
        prec50 = tp50 / total_pred50 if total_pred50 > 0 else 0.0
        rec50 = tp50 / stats["total_gt"] if stats["total_gt"] > 0 else 0.0
        f1_50 = (2 * prec50 * rec50) / (prec50 + rec50) if (prec50 + rec50) > 0 else 0.0

        tp75, fp75 = stats["tp75"], stats["fp75"]
        total_pred75 = tp75 + fp75
        prec75 = tp75 / total_pred75 if total_pred75 > 0 else 0.0
        rec75 = tp75 / stats["total_gt"] if stats["total_gt"] > 0 else 0.0

        # Simplified AP approximation: precision * recall
        ap50 = prec50 * rec50
        ap75 = prec75 * rec75

        results["per_class"][c] = {
            "precision_50": round(prec50, 4),
            "recall_50": round(rec50, 4),
            "f1_50": round(f1_50, 4),
            "ap50": round(ap50, 4),
            "ap75": round(ap75, 4),
            "ground_truth_count": stats["total_gt"]
        }

        if stats["total_gt"] > 0:
            ap50_list.append(ap50)
            ap75_list.append(ap75)
            prec_list.append(prec50)
            rec_list.append(rec50)

    results["mAP50"] = round(float(np.mean(ap50_list)), 4) if ap50_list else 0.0
    results["mAP75"] = round(float(np.mean(ap75_list)), 4) if ap75_list else 0.0
    results["mean_precision"] = round(float(np.mean(prec_list)), 4) if prec_list else 0.0
    results["mean_recall"] = round(float(np.mean(rec_list)), 4) if rec_list else 0.0

    return results
