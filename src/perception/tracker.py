"""
Multi-Object Tracking and Motion Estimation Module.

Maintains track trajectories, assigns track ages, computes 2D image-plane velocity
vectors (vx, vy in px/frame), detects approach/receding trends, and provides
track eviction callbacks to prevent memory accumulation in downstream modules.
"""

import math
from typing import Dict, List, Tuple, Any, Optional, Set
import src.config as config


class TrackRecord:
    """Stores historical states, trajectory, and class evidence for an active track."""
    def __init__(self, track_id: int, centroid: Tuple[float, float], area: float, frame_idx: int, initial_class: str = "car", confidence: float = 0.80):
        self.track_id = track_id
        self.centroids: List[Tuple[float, float]] = [centroid]
        self.areas: List[float] = [area]
        self.timestamps: List[int] = [frame_idx]
        self.class_history: Dict[str, float] = {initial_class: confidence}
        self.first_frame: int = frame_idx
        self.last_frame: int = frame_idx
        self.age: int = 1
        self.missed_frames: int = 0
        self.motion: str = "stationary"
        self.vx: float = 0.0
        self.vy: float = 0.0
        self.speed: float = 0.0

    def add_class_observation(self, class_name: str, confidence: float):
        """Accumulates confidence-weighted evidence for class stabilization."""
        # Exponentially decay older evidence
        for c in self.class_history:
            self.class_history[c] *= 0.88
        self.class_history[class_name] = self.class_history.get(class_name, 0.0) + confidence

    @property
    def dominant_class(self) -> str:
        """Returns the statistically dominant class over recent history."""
        if not self.class_history:
            return "object"
        return max(self.class_history.items(), key=lambda x: x[1])[0]


class MultiObjectTracker:
    """Manages persistent track records and calculates velocity dynamics."""

    def __init__(self, max_history: int = 15, max_missed_frames: int = 5, motion_threshold_px: float = 4.0):
        self.max_history = max_history
        self.max_missed_frames = max_missed_frames
        self.motion_threshold_px = motion_threshold_px
        self.tracks: Dict[int, TrackRecord] = {}
        self.current_frame_idx: int = 0
        self.last_evicted_ids: Set[int] = set()

    def update_tracks(
        self,
        detections: List[Dict[str, Any]],
        frame_idx: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Updates internal tracking records using detection bounding boxes and track_ids.
        """
        if frame_idx is not None:
            self.current_frame_idx = frame_idx
        else:
            self.current_frame_idx += 1

        active_track_ids: Set[int] = set()
        self.last_evicted_ids.clear()

        for det in detections:
            track_id = det.get("track_id")
            bbox = det["bbox"]
            x1, y1, x2, y2 = bbox
            cx = (x1 + x2) / 2.0
            cy = (y1 + y2) / 2.0
            area = max(1.0, (x2 - x1) * (y2 - y1))

            if track_id is None:
                det["motion"] = "stationary"
                det["track_age"] = 1
                det["velocity"] = (0.0, 0.0)
                continue

            active_track_ids.add(track_id)

            cname = det.get("class_name", "car")
            conf = det.get("confidence", 0.80)

            if track_id not in self.tracks:
                record = TrackRecord(track_id, (cx, cy), area, self.current_frame_idx, initial_class=cname, confidence=conf)
                self.tracks[track_id] = record
            else:
                record = self.tracks[track_id]
                record.add_class_observation(cname, conf)
                record.centroids.append((cx, cy))
                record.areas.append(area)
                record.timestamps.append(self.current_frame_idx)
                record.last_frame = self.current_frame_idx
                record.age += 1
                record.missed_frames = 0

                if len(record.centroids) > self.max_history:
                    record.centroids.pop(0)
                    record.areas.pop(0)
                    record.timestamps.pop(0)

                motion_desc, vx, vy, speed = self._estimate_motion_and_velocity(record.centroids, record.areas, record.timestamps)
                record.motion = motion_desc
                record.vx = vx
                record.vy = vy
                record.speed = speed

            rec = self.tracks[track_id]
            # Use smoothed dominant class across observations to eliminate label flicker
            det["class_name"] = rec.dominant_class
            det["motion"] = rec.motion
            det["track_age"] = rec.age
            det["velocity"] = (round(rec.vx, 1), round(rec.vy, 1))
            det["is_confirmed_track"] = rec.age >= 2
            det["speed_px"] = round(rec.speed, 1)

            # Kinematic future trajectory extrapolation (dt = 5, 10, 15 frames)
            if rec.speed > 0.5:
                det["predicted_trajectory"] = [
                    (round(cx + rec.vx * dt, 1), round(cy + rec.vy * dt, 1))
                    for dt in (5, 10, 15)
                ]
            else:
                det["predicted_trajectory"] = [(round(cx, 1), round(cy, 1))]

        # Evict stale / expired tracks
        stale_ids = [tid for tid in self.tracks if tid not in active_track_ids]
        for tid in stale_ids:
            self.tracks[tid].missed_frames += 1
            if self.tracks[tid].missed_frames > self.max_missed_frames:
                self.last_evicted_ids.add(tid)
                del self.tracks[tid]

        return detections

    def _estimate_motion_and_velocity(
        self,
        centroids: List[Tuple[float, float]],
        areas: List[float],
        timestamps: List[int]
    ) -> Tuple[str, float, float, float]:
        """
        Computes 2D displacement, velocity vector, and scale change trend.
        """
        if len(centroids) < 2:
            return "stationary", 0.0, 0.0, 0.0

        prev_cx, prev_cy = centroids[0]
        curr_cx, curr_cy = centroids[-1]
        dt = max(1, timestamps[-1] - timestamps[0])

        dx = curr_cx - prev_cx
        dy = curr_cy - prev_cy
        vx = dx / float(dt)
        vy = dy / float(dt)
        speed = math.hypot(vx, vy)

        area_ratio = areas[-1] / max(1.0, areas[0])
        if area_ratio > 1.22:
            scale_status = "approaching"
        elif area_ratio < 0.82:
            scale_status = "receding"
        else:
            scale_status = ""

        if math.hypot(dx, dy) < self.motion_threshold_px:
            desc = scale_status if scale_status else "stationary"
            return desc, vx, vy, speed

        if abs(dx) > abs(dy):
            direction = "moving right" if dx > 0 else "moving left"
        else:
            direction = "moving down" if dy > 0 else "moving up"

        desc = f"{direction} ({scale_status})" if scale_status else direction
        return desc, vx, vy, speed
