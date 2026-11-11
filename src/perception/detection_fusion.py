"""
Unified Multi-Detector & Hazard Normalization and Fusion Engine for ForensiRoad.
Harmonizes general objects, road distress (potholes/cracks), traffic infrastructure,
eliminates duplicate overlapping boxes across specialist heads, and attaches canonical ontology.
"""

from typing import List, Dict, Any, Tuple
import numpy as np
from src.perception.class_ontology import resolve_to_canonical
from src.perception.sliced_inference import compute_box_iou

class UnifiedPerceptionFusionEngine:
    """
    Normalizes, resolves, and deduplicates detections from diverse perception heads:
    - Primary YOLO26 Road Object Detector
    - Sliced / High-Resolution Small Obstacle Scanner
    - Dedicated Road Distress / Pothole Detector
    - Traffic Signal & Sign Classifier
    """

    def __init__(self, cross_head_iou_threshold: float = 0.50):
        self.cross_head_iou_threshold = cross_head_iou_threshold

    def fuse_frame_detections(
        self,
        general_detections: List[Dict[str, Any]],
        road_damages: List[Dict[str, Any]] = None,
        traffic_elements: List[Dict[str, Any]] = None,
        source_tag: str = "primary_yolo26"
    ) -> List[Dict[str, Any]]:
        """
        Harmonizes and fuses all detection sources into a canonical normalized stream.
        """
        fused = []

        # 1. Normalize General Object Detections
        for d in general_detections:
            norm_d = dict(d)
            c_name = norm_d.get("class_name", "")
            ont = resolve_to_canonical("coco", norm_d.get("class_id", -1))
            if ont:
                norm_d["canonical_name"] = ont["name"]
                norm_d["super_category"] = ont["super"]
            else:
                norm_d["canonical_name"] = c_name
                norm_d["super_category"] = "road_user"

            norm_d["detector_source"] = norm_d.get("source", source_tag)
            fused.append(norm_d)

        # 2. Integrate Road Damages (Potholes, Cracks)
        if road_damages:
            for dmg in road_damages:
                code = dmg.get("damage_code", "D40")
                ont = resolve_to_canonical("rdd2022", code)
                dmg_box = dmg.get("bbox", [0, 0, 0, 0])
                bw = dmg_box[2] - dmg_box[0]
                bh = dmg_box[3] - dmg_box[1]

                dmg_record = {
                    "object_id": len(fused) + 1,
                    "class_id": 40 if code == "D40" else 41,
                    "class_name": dmg.get("damage_type", "Pothole"),
                    "canonical_name": ont["name"] if ont else "pothole",
                    "super_category": "road_hazard",
                    "confidence": dmg.get("confidence", 0.75),
                    "bbox": dmg_box,
                    "bbox_area": round(bw * bh, 1),
                    "center": dmg.get("center", ((dmg_box[0]+dmg_box[2])/2.0, (dmg_box[1]+dmg_box[3])/2.0)),
                    "horizontal_position": "center",
                    "vertical_position": "near" if dmg.get("proximity") == "NEAR" else "medium",
                    "track_id": dmg.get("damage_id", None),
                    "proximity": dmg.get("proximity", "MEDIUM"),
                    "risk": dmg.get("risk", "CAUTION"),
                    "motion": "stationary",
                    "path_relation": dmg.get("path_relation", "INSIDE_DRIVING_PATH"),
                    "detector_source": "rdd2022_damage_engine"
                }
                fused.append(dmg_record)

        # 3. Cross-Head Deduplication (Suppress duplicate overlapping boxes between general and specialist heads)
        deduped = []
        # Sort by confidence descending
        sorted_candidates = sorted(fused, key=lambda x: x.get("confidence", 0.0), reverse=True)

        while len(sorted_candidates) > 0:
            top = sorted_candidates.pop(0)
            deduped.append(top)

            remaining = []
            for c in sorted_candidates:
                # If exact same category or overlapping bounding box from redundant heads
                if c.get("canonical_name") == top.get("canonical_name"):
                    iou = compute_box_iou(top["bbox"], c["bbox"])
                    if iou < self.cross_head_iou_threshold:
                        remaining.append(c)
                else:
                    remaining.append(c)
            sorted_candidates = remaining

        # Re-index object IDs
        for idx, item in enumerate(deduped):
            item["object_id"] = idx + 1

        return deduped
