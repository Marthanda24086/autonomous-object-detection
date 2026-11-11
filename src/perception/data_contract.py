"""
Central Perception Data Contract for ForensiRoad.
Standardizes typed representations for detections, road surface geometry, lane topology,
road damage hazards, roadside infrastructure, blocked lanes, and frame perception results.
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any
import numpy as np


def clip_and_validate_bbox(
    bbox: Tuple[float, float, float, float],
    frame_w: int,
    frame_h: int
) -> Tuple[float, float, float, float]:
    """
    Validates and clips a bounding box (x1, y1, x2, y2) to the frame boundaries [0, W, 0, H].
    Guarantees x1 < x2 and y1 < y2 with non-zero area.
    """
    x1, y1, x2, y2 = bbox
    x1 = float(np.clip(x1, 0, frame_w - 1))
    y1 = float(np.clip(y1, 0, frame_h - 1))
    x2 = float(np.clip(x2, 0, frame_w - 1))
    y2 = float(np.clip(y2, 0, frame_h - 1))

    # Ensure non-inverted
    if x2 <= x1:
        x2 = min(float(frame_w - 1), x1 + 1.0)
    if y2 <= y1:
        y2 = min(float(frame_h - 1), y1 + 1.0)

    return (round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1))


@dataclass
class Detection:
    """Standardized detection entity across all perception heads."""
    detection_id: str
    class_id: int
    class_name: str
    canonical_name: str
    super_category: str  # 'road_user', 'infrastructure', 'road_hazard', 'road_surface'
    bbox_xyxy: Tuple[float, float, float, float]
    confidence: float
    source_model: str
    frame_id: int
    timestamp: float
    track_id: Optional[int] = None
    mask: Optional[np.ndarray] = None
    class_uncertainty: float = 0.0
    localization_uncertainty: float = 0.0
    ground_contact_pt: Optional[Tuple[float, float]] = None
    velocity_px: Tuple[float, float] = (0.0, 0.0)
    motion_state: str = "stationary"  # 'approaching', 'receding', 'stationary', 'lateral'
    lane_assignment: Optional[str] = None  # 'EGO_LANE', 'LEFT_ADJACENT', 'RIGHT_ADJACENT', 'ROADSIDE'
    in_corridor: bool = False
    proximity: str = "FAR"  # 'NEAR', 'MEDIUM', 'FAR'

    def __post_init__(self):
        # Auto-compute ground contact point (bottom-center of bounding box) if not provided
        if self.ground_contact_pt is None:
            x1, y1, x2, y2 = self.bbox_xyxy
            self.ground_contact_pt = ((x1 + x2) / 2.0, y2)

    def to_dict(self) -> Dict[str, Any]:
        """Converts to dictionary for legacy pipeline compatibility."""
        x1, y1, x2, y2 = self.bbox_xyxy
        return {
            "object_id": self.detection_id,
            "label": self.class_name,
            "class_id": self.class_id,
            "class_name": self.class_name,
            "canonical_name": self.canonical_name,
            "super_category": self.super_category,
            "confidence": round(self.confidence, 3),
            "bbox": [x1, y1, x2, y2],
            "bbox_area": round((x2 - x1) * (y2 - y1), 1),
            "center": ((x1 + x2) / 2.0, (y1 + y2) / 2.0),
            "ground_contact_pt": self.ground_contact_pt,
            "track_id": self.track_id,
            "motion": self.motion_state,
            "velocity": self.velocity_px,
            "lane_assignment": self.lane_assignment,
            "in_corridor": self.in_corridor,
            "proximity": self.proximity,
            "source": self.source_model,
            "uncertainty": round(self.class_uncertainty, 3)
        }


@dataclass
class LaneBoundary:
    """Mathematical and spatial representation of an individual lane boundary marking."""
    boundary_id: str
    side: str  # 'LEFT', 'RIGHT', 'CENTER_DIVIDER', 'ROAD_EDGE'
    marking_type: str  # 'SOLID', 'DASHED', 'DOUBLE_SOLID', 'FADED', 'CURB'
    color: str  # 'WHITE', 'YELLOW', 'UNKNOWN'
    polynomial_coeffs: Optional[Tuple[float, float, float]] = None  # (A, B, C) where x = A*y^2 + B*y + C
    points_xy: List[Tuple[int, int]] = field(default_factory=list)
    confidence: float = 0.80
    is_extrapolated: bool = False
    valid_y_range: Tuple[int, int] = (0, 0)


@dataclass
class LaneGeometry:
    """Individual lane corridor representation (e.g. ego lane or adjacent lane)."""
    lane_id: str  # 'EGO_LANE', 'LEFT_LANE_1', 'RIGHT_LANE_1', etc.
    is_ego_lane: bool
    left_boundary: Optional[LaneBoundary] = None
    right_boundary: Optional[LaneBoundary] = None
    centerline_pts: List[Tuple[int, int]] = field(default_factory=list)
    polygon_xy: Optional[np.ndarray] = None  # Closed polygon of drivable lane area
    curvature: str = "STRAIGHT"  # 'STRAIGHT', 'CURVE_LEFT', 'CURVE_RIGHT'
    lane_width_px: float = 0.0
    departure_status: str = "CENTERED"  # 'CENTERED', 'DEPARTING_LEFT', 'DEPARTING_RIGHT'
    lateral_offset_ratio: float = 0.0  # -1.0 (hard left) to +1.0 (hard right), 0.0 = centered
    occupancy_state: str = "CLEAR"  # 'CLEAR', 'PARTIALLY_OBSTRUCTED', 'FULLY_OBSTRUCTED'
    confidence: float = 0.85


@dataclass
class RoadSurfaceGeometry:
    """
    Multi-polygon spatial breakdown separating roadway concepts:
    - Entire Paved Road
    - Currently Drivable Region
    - Ego Lane
    - Adjacent Lanes
    - Road Shoulders
    - Non-Drivable Roadside Areas
    """
    paved_road_polygon: Optional[np.ndarray] = None
    drivable_area_polygon: Optional[np.ndarray] = None
    ego_lane_polygon: Optional[np.ndarray] = None
    left_adjacent_polygon: Optional[np.ndarray] = None
    right_adjacent_polygon: Optional[np.ndarray] = None
    left_shoulder_polygon: Optional[np.ndarray] = None
    right_shoulder_polygon: Optional[np.ndarray] = None
    road_mask: Optional[np.ndarray] = None  # Full binary mask
    drivable_mask: Optional[np.ndarray] = None
    confidence: float = 0.85


@dataclass
class RoadDamageHazard:
    """Specific road distress or pavement defect instance."""
    hazard_id: str
    damage_code: str  # 'D00', 'D10', 'D20', 'D40', 'MANHOLE', 'DEBRIS'
    damage_type: str  # 'Longitudinal Crack', 'Transverse Crack', 'Alligator Crack', 'Pothole', etc.
    severity: str  # 'MILD', 'MODERATE', 'SEVERE'
    bbox_xyxy: Tuple[float, float, float, float]
    confidence: float
    polygon_mask: Optional[np.ndarray] = None
    in_ego_path: bool = False
    proximity: str = "FAR"  # 'NEAR', 'MEDIUM', 'FAR'
    track_age_frames: int = 1
    surface_area_px: float = 0.0


@dataclass
class BlockedLaneEvent:
    """High-level semantic blockage and lane restriction intelligence."""
    lane_id: str  # 'EGO_LANE', 'LEFT_ADJACENT', 'RIGHT_ADJACENT'
    is_ego_lane: bool
    blockage_state: str  # 'CLEAR', 'PARTIALLY_OBSTRUCTED', 'FULLY_OBSTRUCTED', 'CLOSED', 'UNKNOWN'
    blocking_object_ids: List[str] = field(default_factory=list)
    blocking_classes: List[str] = field(default_factory=list)
    available_lateral_clearance_px: float = 0.0
    alternative_lane_candidates: List[str] = field(default_factory=list)  # e.g. ['LEFT_LANE_CLEAR_CANDIDATE']
    evidence_reason: str = "Lane clear"
    confidence: float = 0.85
    timestamp: float = 0.0


@dataclass
class RoadsideStructure:
    """Infrastructure boundaries and peripheral obstacles flanking the road surface."""
    structure_id: str
    category: str  # 'GUARDRAIL', 'CONCRETE_BARRIER', 'CENTRAL_MEDIAN', 'CURB', 'POLE', 'TREE', 'DROPOFF'
    bbox_xyxy: Tuple[float, float, float, float]
    lateral_position: str  # 'LEFT_ROADSIDE', 'RIGHT_ROADSIDE', 'MEDIAN'
    lateral_clearance_px: float = 0.0
    is_intruding_corridor: bool = False
    confidence: float = 0.80


@dataclass
class FramePerceptionResult:
    """Unified master contract aggregating the complete perception output for a single frame."""
    frame_id: int
    timestamp: float
    image_shape_hw: Tuple[int, int]
    weather_condition: str  # 'CLEAR_DAY', 'NIGHT', 'LOW_CONTRAST_FOG', 'HEADLIGHT_GLARE'
    perception_quality: str  # 'HIGH_CONFIDENCE', 'MODERATE_CONFIDENCE', 'LOW_CONFIDENCE', 'PERCEPTION_DEGRADED'
    detections: List[Detection] = field(default_factory=list)
    lane_geometry: Optional[LaneGeometry] = None
    adjacent_lanes: List[LaneGeometry] = field(default_factory=list)
    road_surface: Optional[RoadSurfaceGeometry] = None
    road_damages: List[RoadDamageHazard] = field(default_factory=list)
    roadside_structures: List[RoadsideStructure] = field(default_factory=list)
    blocked_lanes: List[BlockedLaneEvent] = field(default_factory=list)
    overall_risk_status: str = "SAFE"  # 'SAFE', 'CAUTION', 'STOP', 'UNKNOWN', 'LOW_VISIBILITY', 'PERCEPTION_DEGRADED'
    risk_explanation: str = "Nominal cruising conditions"
    fps: float = 0.0
    latency_ms: float = 0.0
    hardware_device: str = "CPU"
