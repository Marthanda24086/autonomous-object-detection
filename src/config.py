"""
Central Configuration Module for Autonomous Navigation Perception System (YOLO26 Upgrade).

Stores all system constants, model configurations, hardware parameters,
lane detection settings, proximity thresholds, risk assessment rules,
and visualization palettes.
"""

import os
import torch
from typing import Dict, List, Tuple, Optional

# Base Project Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")
DATA_DIR = os.path.join(BASE_DIR, "data")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
SCREENSHOTS_DIR = os.path.join(RESULTS_DIR, "screenshots")
DEMO_OUTPUT_DIR = os.path.join(RESULTS_DIR, "demo_output")

for directory in [MODELS_DIR, DATA_DIR, RESULTS_DIR, SCREENSHOTS_DIR, DEMO_OUTPUT_DIR]:
    os.makedirs(directory, exist_ok=True)

# Hardware & Acceleration Configuration (AMD Ryzen 7 AI + NVIDIA RTX 5060)
def detect_device() -> Tuple[str, bool, str]:
    """
    Automatically detects CUDA acceleration availability for NVIDIA GPUs (e.g. RTX 5060).
    Falls back gracefully to CPU if CUDA is unavailable.

    Returns:
        Tuple of (device_string, is_fp16_supported, hardware_description)
    """
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        device = "cuda:0"
        use_fp16 = True
        desc = f"NVIDIA GPU Acceleration: {gpu_name} (CUDA Enabled, FP16)"
    else:
        device = "cpu"
        use_fp16 = False
        desc = "CPU Execution (AMD Ryzen 7 AI Fallback, FP32)"
    return device, use_fp16, desc

DEFAULT_DEVICE, DEFAULT_FP16, HARDWARE_DESCRIPTION = detect_device()

# Primary YOLO26 Model Configurations
DEFAULT_MODEL_NAME = "yolo26n.pt"            # Primary lightweight detector
ACCURATE_MODEL_NAME = "yolo26s.pt"           # High-accuracy optional detector
SEGMENTATION_MODEL_NAME = "yolo26n-sem.pt"   # Semantic segmentation for drivable road surface
INSTANCE_SEG_MODEL_NAME = "yolo26n-seg.pt"   # Instance segmentation optional model
DEPTH_MODEL_NAME = "yolo26n-depth.pt"        # Monocular depth estimation model

# Inference Configuration
DEFAULT_IMGSZ = 640                          # Standard input resolution
HIGH_RES_IMGSZ = 896                         # High-resolution mode for small distant obstacle discovery
CONF_THRESHOLD = 0.35                        # Balanced default confidence threshold
IOU_THRESHOLD = 0.45                         # NMS IoU threshold
MAX_DETECTIONS = 100                         # Maximum detections per frame

# Calibrated Class-Specific Confidence Thresholds (Optimizes Small-Object Recall vs False Positives)
CLASS_CONF_THRESHOLDS: Dict[str, float] = {
    "person": 0.25,        # High safety priority: detect distant/obscured pedestrians early
    "bicycle": 0.25,       # Vulnerable road user
    "motorcycle": 0.28,    # Fast-moving two-wheelers
    "car": 0.35,           # High-precision automotive threshold
    "truck": 0.32,         # Large commercial vehicle
    "bus": 0.32,           # Transit vehicle
    "traffic light": 0.28, # Distant signal heads
    "stop sign": 0.28,     # Critical regulatory signage
    "dog": 0.25,           # Road-crossing animals
    "cat": 0.25,
    "horse": 0.25,
    "D40": 0.25,           # Pothole cavities (safety critical)
    "D00": 0.30,           # Longitudinal crack
    "D10": 0.30,           # Transverse crack
    "D20": 0.30,           # Alligator crack
}

# Model Scheduling Frequencies (Frames) - Optimizes latency on laptop hardware
# Model Scheduling Frequencies (Frames) - Optimizes latency on laptop hardware
# Run primary detection every 1 frame, heavy depth/segmentation at controlled intervals
DETECTION_INTERVAL = 1
LANE_INTERVAL = 1
SEGMENTATION_INTERVAL = 4                   # Run every 4th frame for high FPS
DEPTH_INTERVAL = 3                          # Run every 3rd frame for high FPS
DAMAGE_INTERVAL = 2                         # Run road damage detection every 2nd frame

# Lane Departure Warning States
LANE_STATUS_CENTERED = "CENTERED"
LANE_STATUS_DEPARTING_LEFT = "DEPARTING_LEFT"
LANE_STATUS_DEPARTING_RIGHT = "DEPARTING_RIGHT"
LANE_STATUS_UNKNOWN = "LANE_UNKNOWN"

# High-Priority Obstacle Classes (COCO 80 dataset classes for YOLO26 detection)
ROAD_OBSTACLE_CLASSES = [
    "person", "bicycle", "car", "motorcycle", "bus", "train", "truck",
    "traffic light", "stop sign", "dog", "cat", "horse", "fire hydrant"
]

# Lane Detection Parameters (OpenCV Pipeline)
LANE_CANNY_LOW = 50
LANE_CANNY_HIGH = 150
LANE_GAUSSIAN_KERNEL = 5
LANE_MIN_LINE_LEN = 40
LANE_MAX_LINE_GAP = 50
LANE_SMOOTHING_FRAMES = 5                   # Temporal moving average window
LANE_DEPARTURE_THRESHOLD_PX = 45            # Centroid offset from lane center for lane departure warning

# Drivable Road Semantic Classes (from Cityscapes 19-class map of yolo26n-sem.pt)
SEMANTIC_ROAD_CLASS_ID = 0
SEMANTIC_SIDEWALK_CLASS_ID = 1
SEMANTIC_BUILDING_CLASS_ID = 2
SEMANTIC_WALL_CLASS_ID = 3                  # Concrete dividers / retaining walls
SEMANTIC_FENCE_CLASS_ID = 4                 # Guardrails / safety fences
SEMANTIC_POLE_CLASS_ID = 5                  # Roadside poles
SEMANTIC_TERRAIN_CLASS_ID = 9               # Road shoulders / unpaved margins

# Road Divider & Median Class Categories
DIVIDER_TYPE_MEDIAN = "CENTRAL_MEDIAN"
DIVIDER_TYPE_CONCRETE = "CONCRETE_DIVIDER"
DIVIDER_TYPE_GUARDRAIL = "METAL_GUARDRAIL"
DIVIDER_TYPE_BARRIER = "SAFETY_BARRIER"
DIVIDER_TYPE_CURB = "RAISED_CURB"

# Road Intersection Categories
INTERSECTION_TYPE_NONE = "NONE"
INTERSECTION_TYPE_LEFT_BRANCH = "LEFT_SIDE_ROAD"
INTERSECTION_TYPE_RIGHT_BRANCH = "RIGHT_SIDE_ROAD"
INTERSECTION_TYPE_T_JUNCTION = "T_JUNCTION"
INTERSECTION_TYPE_CROSS = "CROSS_INTERSECTION"
INTERSECTION_TYPE_MERGE = "ROAD_MERGE"

# Road Damage & Pothole Categories (RDD2022 Benchmark Standard)
DAMAGE_CLASSES = {
    "D00": "Longitudinal Crack",
    "D10": "Transverse Crack",
    "D20": "Alligator Crack",
    "D40": "Pothole",
    "BROKEN": "Broken Pavement"
}
ROAD_DAMAGE_MODEL_NAME = "road_damage_yolo26n.pt"

# Relative Proximity Thresholds (bbox area ratio = bbox_area / frame_area)
PROXIMITY_FAR_MAX = 0.04                     # <= 4% screen occupancy -> FAR
PROXIMITY_MEDIUM_MAX = 0.15                  # 4% - 15% -> MEDIUM, > 15% -> NEAR

# Default Static Navigation Corridor (Normalized ratios 0.0 - 1.0)
CORRIDOR_X_MIN_RATIO = 0.30
CORRIDOR_X_MAX_RATIO = 0.70
CORRIDOR_Y_MIN_RATIO = 0.40                  # Horizon start
CORRIDOR_Y_MAX_RATIO = 1.00                  # Bottom of frame

# Traffic Light Recognition
TL_COLOR_UNKNOWN = "UNKNOWN"
TL_COLOR_RED = "RED"
TL_COLOR_YELLOW = "YELLOW"
TL_COLOR_GREEN = "GREEN"

# Risk Assessment States & Colors (BGR format for OpenCV)
STATUS_SAFE = "SAFE"
STATUS_CAUTION = "CAUTION"
STATUS_STOP = "STOP"
STATUS_UNKNOWN = "UNKNOWN"
STATUS_LOW_VISIBILITY = "LOW_VISIBILITY"
STATUS_PERCEPTION_DEGRADED = "PERCEPTION_DEGRADED"

COLOR_SAFE: Tuple[int, int, int] = (0, 220, 0)          # Green
COLOR_CAUTION: Tuple[int, int, int] = (0, 215, 255)     # Yellow / Amber
COLOR_STOP: Tuple[int, int, int] = (0, 0, 255)          # Red
COLOR_DEGRADED: Tuple[int, int, int] = (0, 140, 255)    # Orange / Degraded
COLOR_UNKNOWN: Tuple[int, int, int] = (128, 128, 128)   # Gray
COLOR_CORRIDOR: Tuple[int, int, int] = (255, 191, 0)    # Cyan / Sky Blue
COLOR_LANE_LEFT: Tuple[int, int, int] = (255, 0, 128)   # Magenta
COLOR_LANE_RIGHT: Tuple[int, int, int] = (0, 255, 255)  # Bright Yellow
COLOR_LANE_CENTER: Tuple[int, int, int] = (0, 255, 0)   # Green dashed
COLOR_DRIVABLE: Tuple[int, int, int] = (0, 180, 0)      # Translucent Green overlay
COLOR_SIDEWALK: Tuple[int, int, int] = (180, 100, 0)    # Blue/Gray
COLOR_ROAD_BOUNDARY: Tuple[int, int, int] = (255, 69, 0)# Deep Orange/Red
COLOR_DIVIDER: Tuple[int, int, int] = (255, 0, 255)     # Magenta/Purple
COLOR_INTERSECTION: Tuple[int, int, int] = (0, 165, 255)# Amber/Orange
COLOR_POTHOLE: Tuple[int, int, int] = (0, 0, 255)       # Red
COLOR_CRACK: Tuple[int, int, int] = (0, 140, 255)       # Orange
COLOR_ROADSIDE: Tuple[int, int, int] = (192, 192, 192)  # Silver/Gray
COLOR_PANEL_BG: Tuple[int, int, int] = (15, 15, 15)     # Charcoal Black
COLOR_TEXT: Tuple[int, int, int] = (255, 255, 255)      # White
COLOR_ACCENT: Tuple[int, int, int] = (255, 140, 0)      # Orange accent

# UI & Display Options
WINDOW_NAME = "Autonomous Navigation Perception System [YOLO26]"
FONT_FACE = 0  # cv2.FONT_HERSHEY_SIMPLEX
