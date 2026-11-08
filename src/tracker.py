"""
Backward Compatibility Wrapper for Tracker.

Redirects to src.perception.tracker.
"""

from typing import Dict, List, Any
from src.perception.tracker import MultiObjectTracker


class ObjectTracker:
    """Legacy ObjectTracker wrapper."""
    def __init__(self, max_history: int = 10, motion_threshold: float = 6.0):
        self.tracker = MultiObjectTracker(max_history=max_history, motion_threshold_px=motion_threshold)

    def update_and_estimate_motion(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return self.tracker.update_tracks(detections)
