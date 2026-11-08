"""
Backward Compatibility Wrapper for Risk Assessment.

Redirects to the modular perception implementation in src.perception.
"""

from typing import Dict, List, Tuple, Any, Optional
import src.config as config
from src.perception.proximity_estimation import ProximityEstimator
from src.perception.navigation_corridor import NavigationCorridor
from src.perception.risk_assessment import RiskAssessor

_proximity_estimator = ProximityEstimator()
_navigation_corridor = NavigationCorridor()
_risk_assessor = RiskAssessor()


def estimate_relative_proximity(
    bbox: List[float],
    frame_width: int,
    frame_height: int,
    far_max: float = config.PROXIMITY_FAR_MAX,
    medium_max: float = config.PROXIMITY_MEDIUM_MAX
) -> Tuple[str, float]:
    """Legacy helper for relative proximity estimation."""
    return _proximity_estimator.estimate_proximity(bbox, frame_width, frame_height)


def is_in_navigation_corridor(
    bbox: List[float],
    frame_width: int,
    frame_height: int,
    x_min_ratio: float = config.CORRIDOR_X_MIN_RATIO,
    x_max_ratio: float = config.CORRIDOR_X_MAX_RATIO,
    y_min_ratio: float = config.CORRIDOR_Y_MIN_RATIO,
    y_max_ratio: float = config.CORRIDOR_Y_MAX_RATIO
) -> bool:
    """Legacy helper for corridor intersection check."""
    corr_info = _navigation_corridor.construct_corridor(frame_width, frame_height)
    in_corr, _ = _navigation_corridor.check_obstacle_occupancy(bbox, corr_info, frame_width, frame_height)
    return in_corr


def evaluate_object_risk(
    class_name: str,
    proximity: str,
    in_corridor: bool,
    high_priority_classes: Optional[List[str]] = config.ROAD_OBSTACLE_CLASSES
) -> str:
    """Legacy helper for single object risk classification."""
    risk, _ = _risk_assessor._evaluate_single_object(class_name, proximity, in_corridor, "stationary", "stable")
    return risk


def assess_navigation_risk(
    detections: List[Dict[str, Any]],
    frame_width: int,
    frame_height: int
) -> Dict[str, Any]:
    """Legacy frame-level risk assessment function."""
    corr_info = _navigation_corridor.construct_corridor(frame_width, frame_height)
    for det in detections:
        bbox = det["bbox"]
        prox, area_ratio = _proximity_estimator.estimate_proximity(bbox, frame_width, frame_height)
        in_corr, _ = _navigation_corridor.check_obstacle_occupancy(bbox, corr_info, frame_width, frame_height)
        det["proximity"] = prox
        det["area_ratio"] = area_ratio
        det["in_corridor"] = in_corr

    return _risk_assessor.assess_frame_risk(detections)
