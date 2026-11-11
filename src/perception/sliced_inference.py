"""
Sliced / Tiled Inference Module for ForensiRoad.
Implements Sliced Aided Hyper Inference (SAHI-style) for detecting small distant road obstacles.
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

def non_max_suppression_boxes(
    detections: List[Dict[str, Any]],
    iou_threshold: float = 0.45
) -> List[Dict[str, Any]]:
    """
    Standard Non-Maximum Suppression (NMS) on parsed detection dictionaries.
    """
    if len(detections) <= 1:
        return detections

    # Sort descending by confidence
    sorted_dets = sorted(detections, key=lambda x: x["confidence"], reverse=True)
    kept = []

    while len(sorted_dets) > 0:
        best = sorted_dets.pop(0)
        kept.append(best)

        remaining = []
        for d in sorted_dets:
            # Only suppress if same class or high overlap
            if d["class_id"] == best["class_id"]:
                iou = compute_box_iou(best["bbox"], d["bbox"])
                if iou < iou_threshold:
                    remaining.append(d)
            else:
                remaining.append(d)
        sorted_dets = remaining

    return kept


def run_sliced_inference(
    detector,
    frame: np.ndarray,
    slice_height: int = 512,
    slice_width: int = 512,
    overlap_ratio: float = 0.20,
    iou_threshold: float = 0.45,
    use_tracking: bool = False
) -> List[Dict[str, Any]]:
    """
    Performs sliced window inference across the image frame, maps slice coordinates back to full image,
    and applies global NMS to combine slice predictions with full-frame detections.
    """
    h, w = frame.shape[:2]
    all_detections = []

    # 1. Full-frame standard or tracking pass
    if use_tracking and hasattr(detector, "detect_and_track"):
        base_dets = detector.detect_and_track(frame)
    else:
        base_dets = detector.detect(frame)
    all_detections.extend(base_dets)

    # 2. Sliced passes along horizon (upper half usually sky, focus on y in [0.25*h, 0.85*h])
    y_start = int(h * 0.25)
    y_end = int(h * 0.90)
    step_x = int(slice_width * (1.0 - overlap_ratio))
    step_y = int(slice_height * (1.0 - overlap_ratio))

    y_indices = list(range(y_start, y_end - slice_height + 1, step_y))
    if not y_indices or y_indices[-1] + slice_height < y_end:
        y_indices.append(max(0, y_end - slice_height))

    for y_min in y_indices:
        y_max = min(h, y_min + slice_height)
        y_min_adj = max(0, y_max - slice_height)

        for x_min in range(0, w, step_x):
            x_max = min(w, x_min + slice_width)
            x_min_adj = max(0, x_max - slice_width)

            crop = frame[y_min_adj:y_max, x_min_adj:x_max]
            if crop.shape[0] < 64 or crop.shape[1] < 64:
                continue

            slice_dets = detector.detect(crop)
            for d in slice_dets:
                # Transform bbox from slice coords to global image coords
                bx1, by1, bx2, by2 = d["bbox"]
                gx1 = round(bx1 + x_min_adj, 1)
                gy1 = round(by1 + y_min_adj, 1)
                gx2 = round(bx2 + x_min_adj, 1)
                gy2 = round(by2 + y_min_adj, 1)

                bw = gx2 - gx1
                bh = gy2 - gy1
                d["bbox"] = [gx1, gy1, gx2, gy2]
                d["bbox_area"] = round(bw * bh, 1)
                d["center"] = (round((gx1 + gx2) / 2.0, 1), round((gy1 + gy2) / 2.0, 1))
                d["source"] = "sliced_window"
                all_detections.append(d)

    # 3. Global NMS deduplication
    fused_detections = non_max_suppression_boxes(all_detections, iou_threshold=iou_threshold)
    for idx, d in enumerate(fused_detections):
        d["object_id"] = idx + 1

    return fused_detections
