"""
YOLO26 Object Detector Module for Autonomous Navigation Perception.

Wraps the Ultralytics YOLO26 architecture to perform road obstacle detection,
classification, bounding-box coordinate extraction, spatial positioning,
and multi-object tracking.
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch

import src.config as config
from src.models_manager import ModelManager

logger = logging.getLogger(__name__)


class YOLO26Detector:
    """
    Object detection engine using Ultralytics YOLO26 architecture.
    """

    def __init__(
        self,
        model_name: str = config.DEFAULT_MODEL_NAME,
        model_manager: Optional[ModelManager] = None,
        conf_threshold: float = config.CONF_THRESHOLD,
        iou_threshold: float = config.IOU_THRESHOLD,
        imgsz: int = config.DEFAULT_IMGSZ,
        device: Optional[str] = None
    ):
        """
        Initialize the YOLO26 Object Detector.

        Args:
            model_name: Checkpoint name (e.g. 'yolo26n.pt' or 'yolo26s.pt').
            model_manager: Shared ModelManager instance.
            conf_threshold: Minimum detection confidence.
            iou_threshold: NMS IoU threshold.
            imgsz: Inference image size.
            device: Inference device override.
        """
        self.model_name = model_name
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.imgsz = imgsz

        if model_manager is None:
            self.manager = ModelManager(device=device)
        else:
            self.manager = model_manager

        self.model = self.manager.get_model(self.model_name)
        if self.model is None:
            raise RuntimeError(f"Failed to load YOLO26 detector checkpoint: {self.model_name}")

        self.class_names = getattr(self.model, "names", {})
        logger.info(f"YOLO26 Detector ready: {self.model_name} with {len(self.class_names)} classes.")

        # Performance warm-up to eliminate first-frame latency spikes
        try:
            dummy_frame = np.zeros((self.imgsz, self.imgsz, 3), dtype=np.uint8)
            with torch.inference_mode():
                _ = self.model.predict(
                    source=dummy_frame,
                    imgsz=self.imgsz,
                    verbose=False,
                    device=self.manager.device
                )
            logger.debug(f"Detector warm-up inference completed for {self.model_name}")
        except Exception as e:
            logger.debug(f"Detector warm-up skipped: {e}")

    def detect(
        self,
        frame: np.ndarray,
        classes: Optional[List[int]] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform single-frame object detection without tracking.

        Args:
            frame: OpenCV BGR NumPy image.
            classes: Optional list of class IDs to filter.

        Returns:
            List of structured detection dictionaries.
        """
        if self.model is None or frame is None or frame.size == 0:
            return []

        try:
            with torch.inference_mode():
                results = self.model.predict(
                    source=frame,
                    conf=self.conf_threshold,
                    iou=self.iou_threshold,
                    classes=classes,
                    imgsz=self.imgsz,
                    verbose=False,
                    device=self.manager.device
                )
            return self._parse_detections(results[0], frame.shape)
        except Exception as e:
            logger.warning(f"Detection inference error: {e}")
            return []

    def detect_and_track(
        self,
        frame: np.ndarray,
        tracker_type: str = "bytetrack.yaml",
        classes: Optional[List[int]] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform detection with persistent multi-object tracking (ByteTrack).

        Args:
            frame: OpenCV BGR frame.
            tracker_type: Tracking configuration file.
            classes: Optional class IDs to filter.

        Returns:
            List of structured detection dictionaries including 'track_id'.
        """
        if self.model is None or frame is None or frame.size == 0:
            return []

        try:
            with torch.inference_mode():
                results = self.model.track(
                    source=frame,
                    conf=self.conf_threshold,
                    iou=self.iou_threshold,
                    classes=classes,
                    imgsz=self.imgsz,
                    tracker=tracker_type,
                    persist=True,
                    verbose=False,
                    device=self.manager.device
                )
            return self._parse_detections(results[0], frame.shape)
        except Exception as e:
            logger.warning(f"Tracking error: {e}. Falling back to standard prediction.")
            return self.detect(frame, classes=classes)

    def _parse_detections(self, result: Any, frame_shape: Tuple[int, ...]) -> List[Dict[str, Any]]:
        """
        Parses raw Ultralytics detection outputs into clean, standardized perception records.
        """
        detections = []
        if result is None or result.boxes is None or len(result.boxes) == 0:
            return detections

        h, w = frame_shape[:2]
        boxes = result.boxes

        for idx, box in enumerate(boxes):
            # Extract coordinates [x1, y1, x2, y2] and clip to frame boundaries
            xyxy = box.xyxy[0].cpu().numpy().tolist()
            raw_x1, raw_y1, raw_x2, raw_y2 = [float(c) for c in xyxy]
            x1 = round(float(np.clip(raw_x1, 0, w - 1)), 1)
            y1 = round(float(np.clip(raw_y1, 0, h - 1)), 1)
            x2 = round(float(np.clip(raw_x2, 0, w - 1)), 1)
            y2 = round(float(np.clip(raw_y2, 0, h - 1)), 1)

            if x2 <= x1 or y2 <= y1:
                continue

            conf = float(box.conf[0].cpu().numpy())
            cls_id = int(box.cls[0].cpu().numpy())
            cls_name = self.class_names.get(cls_id, f"class_{cls_id}")

            # Apply Calibrated Class-Specific Thresholds
            calibrated_min_conf = config.CLASS_CONF_THRESHOLDS.get(cls_name, self.conf_threshold)
            if conf < calibrated_min_conf:
                continue

            # Track ID if tracking is active
            track_id = None
            if box.id is not None:
                track_id = int(box.id[0].cpu().numpy())

            # Bounding box geometry
            bw = max(1.0, x2 - x1)
            bh = max(1.0, y2 - y1)
            bbox_area = round(bw * bh, 1)
            cx = round((x1 + x2) / 2.0, 1)
            cy = round((y1 + y2) / 2.0, 1)
            ground_pt = (cx, y2)

            # Spatial horizontal classification
            if cx < w * 0.33:
                h_pos = "left"
            elif cx > w * 0.67:
                h_pos = "right"
            else:
                h_pos = "center"

            # Spatial vertical classification
            if cy < h * 0.50:
                v_pos = "far"
            elif cy < h * 0.75:
                v_pos = "medium"
            else:
                v_pos = "near"

            detections.append({
                "object_id": idx + 1,
                "class_id": cls_id,
                "class_name": cls_name,
                "confidence": round(conf, 3),
                "bbox": [x1, y1, x2, y2],
                "bbox_area": bbox_area,
                "center": (cx, cy),
                "ground_contact_pt": ground_pt,
                "horizontal_position": h_pos,
                "vertical_position": v_pos,
                "track_id": track_id,
                "proximity": "FAR",          # Evaluated by proximity module
                "risk": config.STATUS_SAFE,  # Evaluated by risk assessment module
                "motion": "stationary",      # Evaluated by tracking module
                "depth_m": None              # Evaluated by depth module
            })

        # Post-process: check for cyclist classification (person overlapping bicycle)
        self._tag_cyclists(detections)

        # Suppress duplicate multi-class vehicle bounding box conflicts (e.g. car vs truck)
        detections = self._suppress_duplicate_vehicle_boxes(detections)

        return detections

    def _suppress_duplicate_vehicle_boxes(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Suppresses duplicate overlapping detections on the same vehicle."""
        if len(detections) <= 1:
            return detections

        vehicle_classes = {"car", "truck", "bus"}
        sorted_dets = sorted(detections, key=lambda x: x["confidence"], reverse=True)
        kept = []
        for d in sorted_dets:
            is_dup = False
            if d["class_name"] in vehicle_classes:
                for k in kept:
                    if k["class_name"] in vehicle_classes:
                        b1 = d["bbox"]
                        b2 = k["bbox"]
                        ix1, iy1 = max(b1[0], b2[0]), max(b1[1], b2[1])
                        ix2, iy2 = min(b1[2], b2[2]), min(b1[3], b2[3])
                        inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
                        a1 = (b1[2] - b1[0]) * (b1[3] - b1[1])
                        a2 = (b2[2] - b2[0]) * (b2[3] - b2[1])
                        union = a1 + a2 - inter
                        if union > 0 and (inter / union) >= 0.70:
                            is_dup = True
                            break
            if not is_dup:
                kept.append(d)
        return kept

    def _tag_cyclists(self, detections: List[Dict[str, Any]]) -> None:
        """
        Derives cyclist classification when person bounding box significantly overlaps bicycle.
        COCO has 'person' and 'bicycle' separately.
        """
        persons = [d for d in detections if d["class_name"] == "person"]
        bicycles = [d for d in detections if d["class_name"] == "bicycle"]

        for p in persons:
            px1, py1, px2, py2 = p["bbox"]
            for b in bicycles:
                bx1, by1, bx2, by2 = b["bbox"]
                # Compute IoU/overlap
                ix1, iy1 = max(px1, bx1), max(py1, by1)
                ix2, iy2 = min(px2, bx2), min(py2, by2)
                if ix2 > ix1 and iy2 > iy1:
                    inter_area = (ix2 - ix1) * (iy2 - iy1)
                    p_area = p["bbox_area"]
                    if p_area > 0 and (inter_area / p_area) > 0.25:
                        p["class_name"] = "cyclist"
                        break
