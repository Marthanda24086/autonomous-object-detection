"""
Pothole and Road Damage Perception Module.

Features:
- RDD2022 Benchmark Standards:
  * D40: Potholes
  * D00: Longitudinal Cracks
  * D10: Transverse Cracks
  * D20: Alligator Cracks
  * BROKEN: Broken Pavement
- Multi-scale / Horizon ROI slicing for small & distant pothole resolution
- CLAHE adaptive contrast normalization for shadows, wet pavement, and harsh sunlight
- Temporal Tracking & Confirmation: TemporalDamageTracker suppresses 1-frame transient visual artifacts
- Path-relative hazard classification:
  * INSIDE_DRIVING_PATH
  * NEAR_DRIVING_PATH
  * OUTSIDE_DRIVING_PATH
"""

import os
import math
import logging
from typing import Dict, List, Tuple, Optional, Any
import cv2
import numpy as np

import src.config as config
from src.models_manager import ModelManager

logger = logging.getLogger(__name__)


class DamageTrackRecord:
    """Stores temporal state and multi-frame consistency metrics for a detected road defect."""
    def __init__(self, track_id: int, code: str, bbox: List[int], confidence: float, frame_idx: int):
        self.track_id = track_id
        self.code = code
        self.bbox = bbox
        self.confidences = [confidence]
        self.centroids = [((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0)]
        self.first_frame = frame_idx
        self.last_frame = frame_idx
        self.hits = 1
        self.missed_frames = 0
        self.confirmed = False  # Requires min 2 frames to confirm

    def update(self, bbox: List[int], confidence: float, frame_idx: int):
        self.bbox = bbox
        self.confidences.append(confidence)
        if len(self.confidences) > 8:
            self.confidences.pop(0)
        self.centroids.append(((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0))
        if len(self.centroids) > 8:
            self.centroids.pop(0)
        self.last_frame = frame_idx
        self.hits += 1
        self.missed_frames = 0
        if self.hits >= 2:
            self.confirmed = True

    @property
    def smoothed_confidence(self) -> float:
        return float(np.mean(self.confidences))


class TemporalDamageTracker:
    """Associates road damage detections across video frames to eliminate flickering artifacts."""
    def __init__(self, max_distance_px: float = 65.0, max_missed: int = 4):
        self.max_distance_px = max_distance_px
        self.max_missed = max_missed
        self.tracks: Dict[int, DamageTrackRecord] = {}
        self.next_id = 1
        self.current_frame = 0

    def update(self, raw_damages: List[Dict[str, Any]], frame_idx: int) -> List[Dict[str, Any]]:
        self.current_frame = frame_idx
        matched_track_ids = set()

        for dmg in raw_damages:
            x1, y1, x2, y2 = dmg["bbox"]
            cx = (x1 + x2) / 2.0
            cy = (y1 + y2) / 2.0
            conf = dmg["confidence"]
            code = dmg["damage_code"]

            best_tid = None
            min_dist = float("inf")

            for tid, track in self.tracks.items():
                if tid in matched_track_ids:
                    continue
                last_cx, last_cy = track.centroids[-1]
                dist = math.hypot(cx - last_cx, cy - last_cy)
                if dist < self.max_distance_px and dist < min_dist:
                    min_dist = dist
                    best_tid = tid

            if best_tid is not None:
                self.tracks[best_tid].update(dmg["bbox"], conf, frame_idx)
                matched_track_ids.add(best_tid)
                dmg["damage_id"] = best_tid
                dmg["is_confirmed"] = self.tracks[best_tid].confirmed
                dmg["confidence"] = round(self.tracks[best_tid].smoothed_confidence, 2)
            else:
                tid = self.next_id
                self.next_id += 1
                self.tracks[tid] = DamageTrackRecord(tid, code, dmg["bbox"], conf, frame_idx)
                matched_track_ids.add(tid)
                dmg["damage_id"] = tid
                dmg["is_confirmed"] = False

        # Age and purge missing tracks
        stale_tids = [tid for tid in self.tracks if tid not in matched_track_ids]
        for tid in stale_tids:
            self.tracks[tid].missed_frames += 1
            if self.tracks[tid].missed_frames > self.max_missed:
                del self.tracks[tid]

        return raw_damages


class RoadDamageDetector:
    """
    Road Damage Perception Engine.
    Detects potholes, surface cracks, and structural road defects with multi-scale
    horizon slicing and temporal multi-frame confirmation.
    """

    def __init__(
        self,
        model_manager: Optional[ModelManager] = None,
        model_name: str = config.ROAD_DAMAGE_MODEL_NAME,
        conf_threshold: float = 0.30,
        device: Optional[str] = None
    ):
        self.model_name = model_name
        self.conf_threshold = conf_threshold
        self.device = device
        self.temporal_tracker = TemporalDamageTracker()

        if model_manager is None:
            self.manager = ModelManager(device=device)
        else:
            self.manager = model_manager

        self.model = self.manager.get_model(self.model_name)
        if self.model is not None:
            self.is_custom_model_active = True
            logger.info(f"Loaded dedicated road damage checkpoint: {self.model_name}")
        else:
            self.is_custom_model_active = False
            logger.info(
                f"Dedicated checkpoint '{self.model_name}' not yet trained. "
                "RoadDamageDetector running with CV cavity/texture gradient detector."
            )

    def detect_damage(
        self,
        frame: np.ndarray,
        drivable_mask: Optional[np.ndarray] = None,
        corridor_info: Optional[Dict[str, Any]] = None,
        frame_idx: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Detects road defects (potholes, cracks, cavities) in the frame.

        Args:
            frame: OpenCV BGR NumPy frame.
            drivable_mask: Binary mask of drivable road surface.
            corridor_info: Active navigation corridor coordinates.
            frame_idx: Frame index for temporal tracking.

        Returns:
            List of detected road damage records.
        """
        if frame is None or frame.size == 0:
            return []

        h, w = frame.shape[:2]
        damage_items: List[Dict[str, Any]] = []

        # Path A: Custom YOLO26 Road Damage Model Inference
        if self.is_custom_model_active and self.model is not None:
            try:
                results = self.model.predict(
                    source=frame,
                    conf=self.conf_threshold,
                    imgsz=config.DEFAULT_IMGSZ,
                    verbose=False,
                    device=self.manager.device
                )
                if results and len(results) > 0 and results[0].boxes:
                    for idx, box in enumerate(results[0].boxes):
                        xyxy = box.xyxy[0].cpu().numpy().tolist()
                        x1, y1, x2, y2 = [int(v) for v in xyxy]
                        conf = float(box.conf[0].cpu().numpy())
                        cls_id = int(box.cls[0].cpu().numpy())
                        cname = self.model.names.get(cls_id, "D40")

                        item = self._build_damage_record(
                            idx=idx + 1,
                            code=cname,
                            conf=conf,
                            bbox=[x1, y1, x2, y2],
                            frame_w=w,
                            frame_h=h,
                            drivable_mask=drivable_mask,
                            corridor_info=corridor_info,
                            is_dl=True
                        )
                        damage_items.append(item)
            except Exception as e:
                logger.warning(f"Error during road damage model inference: {e}")

        # Path B: Multi-scale CV Pothole Cavity & Crack Gradient Extractor
        if not damage_items:
            cv_items = self._detect_cavities_multiscale(frame, drivable_mask, corridor_info, w, h)
            damage_items.extend(cv_items)

        # Apply Temporal Confirmation Tracking
        damage_items = self.temporal_tracker.update(damage_items, frame_idx)

        return damage_items

    def _detect_cavities_multiscale(
        self,
        frame: np.ndarray,
        drivable_mask: Optional[np.ndarray],
        corridor_info: Optional[Dict[str, Any]],
        frame_w: int,
        frame_h: int
    ) -> List[Dict[str, Any]]:
        """
        Multi-scale cavity extractor with CLAHE contrast normalization.
        Focuses on the road horizon downwards ($0.45H$ to $H$).
        """
        items: List[Dict[str, Any]] = []
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Apply CLAHE to resolve potholes under harsh sunlight and shadowing
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Region of interest: road horizon down to bottom
        y_horizon = int(frame_h * 0.45)
        roi_mask = np.zeros((frame_h, frame_w), dtype=np.uint8)
        roi_mask[y_horizon:frame_h, :] = 255
        if drivable_mask is not None:
            roi_mask = cv2.bitwise_and(roi_mask, drivable_mask)

        # Adaptive thresholding for localized surface depressions
        blurred = cv2.GaussianBlur(enhanced, (7, 7), 0)
        adaptive_dark = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 9
        )
        cavity_mask = cv2.bitwise_and(adaptive_dark, roi_mask)

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        cavity_mask = cv2.morphologyEx(cavity_mask, cv2.MORPH_OPEN, kernel)

        contours, _ = cv2.findContours(cavity_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        min_pothole_area = (frame_w * frame_h) * 0.0006
        max_pothole_area = (frame_w * frame_h) * 0.08

        idx = 1
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if min_pothole_area < area < max_pothole_area:
                x, y, bw, bh = cv2.boundingRect(cnt)
                aspect_ratio = float(bw) / float(max(1, bh))

                if 0.35 <= aspect_ratio <= 2.6:
                    code = "D40"  # Pothole
                    conf = min(0.89, 0.52 + (area / max_pothole_area) * 0.40)
                else:
                    code = "D00" if aspect_ratio < 0.35 else "D10"  # Longitudinal vs Transverse crack
                    conf = 0.65

                item = self._build_damage_record(
                    idx=idx,
                    code=code,
                    conf=conf,
                    bbox=[x, y, x + bw, y + bh],
                    frame_w=frame_w,
                    frame_h=frame_h,
                    drivable_mask=drivable_mask,
                    corridor_info=corridor_info,
                    is_dl=False
                )
                items.append(item)
                idx += 1
                if idx > 8:
                    break

        return items

    def _build_damage_record(
        self,
        idx: int,
        code: str,
        conf: float,
        bbox: List[int],
        frame_w: int,
        frame_h: int,
        drivable_mask: Optional[np.ndarray],
        corridor_info: Optional[Dict[str, Any]],
        is_dl: bool
    ) -> Dict[str, Any]:
        """Constructs standardized damage perception record with 3-tier path classification."""
        x1, y1, x2, y2 = bbox
        bw = max(1, x2 - x1)
        bh = max(1, y2 - y1)
        cx = int((x1 + x2) / 2.0)
        cy = int((y1 + y2) / 2.0)

        # Proximity assessment
        area_ratio = float(bw * bh) / float(frame_w * frame_h)
        if area_ratio > config.PROXIMITY_MEDIUM_MAX or y2 > frame_h * 0.82:
            prox = "NEAR"
        elif area_ratio > config.PROXIMITY_FAR_MAX or y2 > frame_h * 0.62:
            prox = "MEDIUM"
        else:
            prox = "FAR"

        # Check drivable road overlap
        in_drivable = True
        if drivable_mask is not None:
            sample_y = min(frame_h - 1, max(0, cy))
            sample_x = min(frame_w - 1, max(0, cx))
            in_drivable = bool(drivable_mask[sample_y, sample_x] > 0)

        # Path-relative classification: INSIDE_DRIVING_PATH, NEAR_DRIVING_PATH, OUTSIDE_DRIVING_PATH
        corr_x_min = corridor_info.get("x_min", int(frame_w * 0.30)) if corridor_info else int(frame_w * 0.30)
        corr_x_max = corridor_info.get("x_max", int(frame_w * 0.70)) if corridor_info else int(frame_w * 0.70)
        corr_y_min = corridor_info.get("y_min", int(frame_h * 0.40)) if corridor_info else int(frame_h * 0.40)

        in_corridor = not (x2 < corr_x_min or x1 > corr_x_max or y2 < corr_y_min)

        if in_corridor:
            path_relation = "INSIDE_DRIVING_PATH"
        elif abs(x2 - corr_x_min) < 60 or abs(x1 - corr_x_max) < 60:
            path_relation = "NEAR_DRIVING_PATH"
        else:
            path_relation = "OUTSIDE_DRIVING_PATH"

        type_desc = config.DAMAGE_CLASSES.get(code, "Road Surface Defect")

        return {
            "damage_id": idx,
            "damage_code": code,
            "damage_type": type_desc,
            "confidence": round(conf, 2),
            "bbox": [x1, y1, x2, y2],
            "center": (cx, cy),
            "in_drivable_road": in_drivable,
            "in_corridor": in_corridor,
            "path_relation": path_relation,
            "proximity": prox,
            "is_confirmed": False,
            "is_deep_learning": is_dl
        }
