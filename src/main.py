"""
Main Application Pipeline Engine for Autonomous Navigation Perception System (YOLO26 Upgrade).

Coordinates video acquisition, universal input parsing, YOLO26 object detection,
multi-object tracking, road surface & boundary detection, road dividers/medians,
side road & intersection recognition, pothole/road damage detection, roadside hazard classification,
relative proximity estimation, multi-source navigation corridor analysis, and explainable
multi-hazard collision risk assessment.
"""

import sys
import os
import time
import argparse
import logging
from typing import Dict, Any, Union, Optional, List
import cv2
import numpy as np

# Add project base directory to sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import src.config as config
from src.input_handler import InputHandler, SourceKind
from src.models_manager import ModelManager
from src.detector import YOLO26Detector
from src.perception.lane_detection import LaneDetector
from src.perception.road_detection import RoadDetector
from src.perception.road_segmentation import RoadSegmenter
from src.perception.road_divider_detection import RoadDividerDetector
from src.perception.intersection_detection import IntersectionDetector
from src.perception.road_damage_detection import RoadDamageDetector
from src.perception.roadside_detection import RoadsideDetector
from src.perception.traffic_recognition import TrafficRecognizer
from src.perception.depth_estimation import DepthEstimator
from src.perception.tracker import MultiObjectTracker
from src.perception.proximity_estimation import ProximityEstimator
from src.perception.navigation_corridor import NavigationCorridor
from src.perception.risk_assessment import RiskAssessor
from src.perception.blocked_lane_intelligence import BlockedLaneIntelligence
from src.perception.sliced_inference import run_sliced_inference
from src.perception.weather_robustness import adaptive_adverse_weather_enhancement
from src.perception.detection_fusion import UnifiedPerceptionFusionEngine
from src.visualization import DashboardVisualizer
from src.video_pipeline import (
    fit_frame_to_display,
    create_robust_video_writer,
    get_video_properties,
    read_image_robust,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def load_yaml_config(config_path: str) -> Dict[str, Any]:
    """Loads configuration settings from a YAML file if provided."""
    try:
        import yaml
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f)
                logger.info(f"Loaded configuration settings from '{config_path}'")
                return cfg or {}
        else:
            logger.warning(f"Config file '{config_path}' not found. Using defaults.")
    except Exception as e:
        logger.warning(f"Failed to parse YAML config: {e}. Using CLI/defaults.")
    return {}


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Deep Learning-Based Real-Time Object Detection for Autonomous Navigation Systems [YOLO26]"
    )
    parser.add_argument(
        "--source",
        type=str,
        default="0",
        help="Input source: '0' for webcam, file path (.mp4, .jpg, .mkv, .avi, etc.), folder ('data/images/'), or stream ('rtsp://...')."
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to optional YAML configuration file (e.g. 'src/config.yaml')."
    )
    parser.add_argument(
        "--model",
        type=str,
        default=config.DEFAULT_MODEL_NAME,
        help=f"YOLO26 model checkpoint name (default: {config.DEFAULT_MODEL_NAME}). E.g. 'yolo26n.pt' or 'yolo26s.pt'."
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=config.CONF_THRESHOLD,
        help=f"Confidence threshold (default: {config.CONF_THRESHOLD})."
    )
    parser.add_argument(
        "--iou",
        type=float,
        default=config.IOU_THRESHOLD,
        help=f"NMS IoU threshold (default: {config.IOU_THRESHOLD})."
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=config.DEFAULT_IMGSZ,
        help=f"Inference image resolution (default: {config.DEFAULT_IMGSZ})."
    )
    parser.add_argument(
        "--resize-to",
        type=int,
        default=None,
        help="Downscale frame width to target size (e.g. 1280 or 1920) for accelerated inference on 4K footage."
    )
    parser.add_argument(
        "--skip-frames",
        type=int,
        default=1,
        help="Process every Nth frame (default: 1 = all frames, 2 = every 2nd frame)."
    )
    parser.add_argument(
        "--device",
        type=str,
        default="",
        help="Inference device ('cuda:0', 'cpu', or empty for automatic detection)."
    )
    parser.add_argument(
        "--no-track",
        action="store_true",
        help="Disable multi-object tracking (ByteTrack)."
    )
    parser.add_argument(
        "--enable-lanes",
        action="store_true",
        help="Enable optional detected road lane curve overlays."
    )
    parser.add_argument(
        "--enable-road",
        action="store_true",
        help="Enable advanced road surface, boundaries, and drivable polygon extraction."
    )
    parser.add_argument(
        "--enable-dividers",
        action="store_true",
        help="Enable road divider, central median, and guardrail detection."
    )
    parser.add_argument(
        "--enable-intersections",
        action="store_true",
        help="Enable side road, branching path, and intersection detection."
    )
    parser.add_argument(
        "--enable-damage",
        action="store_true",
        help="Enable pothole and road damage detection (RDD2022 standards: D40, D00, D10, D20)."
    )
    parser.add_argument(
        "--enable-sahi",
        action="store_true",
        help="Enable Sliced Aided Hyper Inference (SAHI) for detecting small distant road obstacles along the horizon."
    )
    parser.add_argument(
        "--enable-weather-adapt",
        action="store_true",
        help="Enable adaptive adverse weather & low-light illumination enhancement (CLAHE + anti-glare filtering)."
    )
    parser.add_argument(
        "--enable-fusion",
        action="store_true",
        help="Enable unified multi-detector and canonical ontology perception fusion."
    )
    parser.add_argument(
        "--enable-seg",
        action="store_true",
        help="Enable semantic road & drivable area segmentation (yolo26n-sem.pt)."
    )
    parser.add_argument(
        "--enable-depth",
        action="store_true",
        help="Enable monocular depth estimation (yolo26n-depth.pt)."
    )
    parser.add_argument(
        "--no-traffic",
        action="store_true",
        help="Disable traffic light & sign recognition."
    )
    parser.add_argument(
        "--no-corridor",
        action="store_true",
        help="Hide navigation corridor visualization."
    )
    parser.add_argument(
        "--no-hud",
        action="store_true",
        help="Hide HUD telemetry dashboard panel."
    )
    parser.add_argument(
        "--no-bev",
        action="store_true",
        help="Hide Bird's-Eye-View (BEV) radar top-down display inset."
    )
    parser.add_argument(
        "--fit-window",
        action="store_true",
        help="Downscale display window to fit small screens (default is False: true to native size)."
    )
    parser.add_argument(
        "--save-output",
        type=str,
        default=None,
        help="Path or directory to save annotated output (e.g. results/demo_output/output.mp4)."
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Run in benchmark mode to log detailed latency percentiles."
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without displaying GUI windows (ideal for automated benchmarking and headless testing)."
    )
    parser.add_argument(
        "--max-frames",
        type=int,
        default=None,
        help="Optional maximum number of frames to process before terminating (useful for quick benchmarks and tests)."
    )

    args = parser.parse_args()

    # Apply YAML config overrides if provided
    if args.config:
        cfg = load_yaml_config(args.config)
        if "model" in cfg and args.model == config.DEFAULT_MODEL_NAME:
            args.model = cfg["model"]
        if "device" in cfg and not args.device:
            args.device = cfg["device"]
        if "conf_threshold" in cfg and args.conf == config.CONF_THRESHOLD:
            args.conf = float(cfg["conf_threshold"])
        if "iou_threshold" in cfg and args.iou == config.IOU_THRESHOLD:
            args.iou = float(cfg["iou_threshold"])
        if "imgsz" in cfg and args.imgsz == config.DEFAULT_IMGSZ:
            args.imgsz = int(cfg["imgsz"])
        if "resize_to" in cfg and args.resize_to is None:
            args.resize_to = cfg["resize_to"]
        if "skip_frames" in cfg and args.skip_frames == 1:
            args.skip_frames = int(cfg["skip_frames"])
        if "headless" in cfg and not args.headless:
            args.headless = bool(cfg["headless"])
        if cfg.get("tracking") is False:
            args.no_track = True
        if cfg.get("lanes") is True:
            args.enable_lanes = True
        if cfg.get("road") is True:
            args.enable_road = True
        if cfg.get("dividers") is True:
            args.enable_dividers = True
        if cfg.get("intersections") is True:
            args.enable_intersections = True
        if cfg.get("damage") is True:
            args.enable_damage = True
        if cfg.get("segmentation") is True:
            args.enable_seg = True
        if cfg.get("depth") is True:
            args.enable_depth = True
        if cfg.get("traffic_elements") is False:
            args.no_traffic = True
        if cfg.get("corridor") is False:
            args.no_corridor = True
        if cfg.get("hud") is False:
            args.no_hud = True
        if cfg.get("sahi") is True:
            args.enable_sahi = True
        if cfg.get("weather_adapt") is True:
            args.enable_weather_adapt = True
        if cfg.get("fusion") is True:
            args.enable_fusion = True

    return args


def process_image(
    image_path: str,
    detector: YOLO26Detector,
    lane_detector: LaneDetector,
    road_detector: Optional[RoadDetector],
    road_segmenter: Optional[RoadSegmenter],
    divider_detector: Optional[RoadDividerDetector],
    intersection_detector: Optional[IntersectionDetector],
    damage_detector: Optional[RoadDamageDetector],
    roadside_detector: RoadsideDetector,
    depth_estimator: Optional[DepthEstimator],
    traffic_recognizer: TrafficRecognizer,
    proximity_estimator: ProximityEstimator,
    navigation_corridor: NavigationCorridor,
    risk_assessor: RiskAssessor,
    visualizer: DashboardVisualizer,
    args: argparse.Namespace,
    output_override: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Processes a static image input."""
    logger.info(f"Loading image from: '{image_path}'")
    frame = read_image_robust(image_path)
    if frame is None or frame.size == 0:
        logger.error(f"Failed to read image at '{image_path}'. Ensure the file exists and is supported.")
        return None

    h, w = frame.shape[:2]

    # Optional resize for acceleration
    if args.resize_to and w > args.resize_to:
        target_w = int(args.resize_to)
        target_h = int(h * (target_w / float(w)))
        logger.info(f"Downscaling image from {w}x{h} to {target_w}x{target_h}")
        frame = cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_AREA)
        h, w = frame.shape[:2]

    # Optional Adverse Weather & Illumination Enhancement
    weather_info = None
    if getattr(args, "enable_weather_adapt", False):
        frame, weather_info = adaptive_adverse_weather_enhancement(frame)
        if weather_info.get("enhanced"):
            logger.info(f"[WEATHER] Applied adaptive enhancement for condition: {weather_info.get('condition_tag')}")

    t0 = time.perf_counter()

    # 1. Object Detection (Standard or Sliced Aided Hyper Inference)
    t_det_start = time.perf_counter()
    if getattr(args, "enable_sahi", False):
        detections = run_sliced_inference(
            detector=detector,
            frame=frame,
            slice_height=512,
            slice_width=512,
            overlap_ratio=0.20,
            iou_threshold=args.iou
        )
    else:
        detections = detector.detect(frame)
    det_ms = (time.perf_counter() - t_det_start) * 1000.0

    # 2. Road Surface & Boundary Detection
    road_info = None
    if road_detector and (args.enable_road or args.enable_seg):
        road_info = road_detector.detect_road(frame)

    # 3. Lane Detection
    lane_info = None
    if args.enable_lanes:
        veh_boxes = [d["bbox"] for d in detections if d.get("class_name") in ["car", "truck", "bus"]]
        lane_info = lane_detector.detect_lanes(frame, obstacle_boxes=veh_boxes)

    # 4. Monocular Depth Estimation
    depth_map = None
    if depth_estimator and args.enable_depth:
        depth_map = depth_estimator.estimate_depth(frame)

    # 5. Road Dividers & Medians
    dividers = None
    if divider_detector and args.enable_dividers:
        sem_m = road_info.get("semantic_class_mask") if road_info else None
        dividers = divider_detector.detect_dividers(frame, depth_map=depth_map, semantic_mask=sem_m)

    # 6. Side Roads & Intersections
    intersection_info = None
    if intersection_detector and args.enable_intersections:
        drivable_m = road_info.get("drivable_mask") if road_info else None
        intersection_info = intersection_detector.detect_intersections(frame, drivable_m)

    # 7. Navigation Corridor & Occupancy
    corridor_info = navigation_corridor.construct_corridor(
        frame_width=w,
        frame_height=h,
        lane_info=lane_info,
        road_info=road_info,
        dividers=dividers
    )

    # 8. Potholes & Road Damage Detection
    road_damages = None
    if damage_detector and args.enable_damage:
        drivable_m = road_info.get("drivable_mask") if road_info else None
        road_damages = damage_detector.detect_damage(frame, drivable_mask=drivable_m, corridor_info=corridor_info)

    # Multi-head Perception Fusion & Canonical Ontology Normalization
    if getattr(args, "enable_fusion", False) or getattr(args, "enable_damage", False):
        fusion_engine = UnifiedPerceptionFusionEngine()
        detections = fusion_engine.fuse_frame_detections(
            general_detections=detections,
            road_damages=road_damages,
            source_tag=args.model
        )

    # 9. Roadside Object Classification
    drivable_m = road_info.get("drivable_mask") if road_info else None
    roadside_detector.classify_roadside_objects(detections, drivable_m, corridor_info, w, h)

    # 10. Traffic Elements Analysis
    if not args.no_traffic:
        detections = traffic_recognizer.process_traffic_elements(frame, detections)

    # 11. Per-Object Corridor & Proximity Analysis
    for det in detections:
        in_corr, overlap = navigation_corridor.check_obstacle_occupancy(det["bbox"], corridor_info, w, h)
        det["in_corridor"] = in_corr
        det["corridor_overlap"] = overlap

        d_val, d_trend = depth_estimator.extract_object_depth(depth_map, det["bbox"]) if depth_estimator else (None, "unavailable")
        det["depth_m"] = d_val
        det["depth_trend"] = d_trend

        prox, area_ratio = proximity_estimator.estimate_proximity(det["bbox"], w, h, depth_val=d_val)
        det["proximity"] = prox
        det["area_ratio"] = area_ratio

    # 11.5 Blocked Lane Intelligence Evaluation
    blocked_lane_intel = BlockedLaneIntelligence()
    ego_poly = (corridor_info.get("corridor_polygon") or corridor_info.get("polygon")) if corridor_info else None
    blocked_ev = blocked_lane_intel.evaluate_lane_blockage(
        detections=detections,
        ego_corridor_polygon=ego_poly,
        frame_width=w,
        frame_height=h,
        road_damages=road_damages
    )

    # 12. Multi-Hazard Collision & Safety Risk Assessment
    tl_state = next((d.get("traffic_light_state") for d in detections if d.get("traffic_light_state")), None)
    dep_stat = lane_info.get("departure_status") if lane_info else None
    risk_result = risk_assessor.assess_frame_risk(
        detections=detections,
        traffic_light_state=tl_state,
        road_damages=road_damages,
        dividers=dividers,
        intersection_info=intersection_info,
        lane_departure_status=dep_stat,
        blocked_lane_event=blocked_ev,
        weather_condition=weather_info.get("condition_tag") if weather_info else None
    )

    total_ms = (time.perf_counter() - t0) * 1000.0
    perf = {
        "fps": 1000.0 / max(1.0, total_ms),
        "total_ms": total_ms,
        "det_ms": det_ms,
        "frame_id": 1,
        "source_timestamp_ms": 0.0,
        "completion_timestamp": time.time(),
        "result_age_ms": total_ms,
        "weather": weather_info.get("condition_tag", "CLEAR_DAY") if weather_info else None
    }

    # 13. Render Multi-Layer Perception HUD
    annotated = visualizer.render(
        frame=frame,
        risk_result=risk_result,
        lane_info=lane_info,
        road_info=road_info,
        dividers=dividers,
        intersection_info=intersection_info,
        road_damages=road_damages,
        corridor_info=corridor_info,
        perf_metrics=perf,
        model_name=args.model,
        device_desc=detector.manager.hardware_desc
    )

    logger.info(f"Processed image in {total_ms:.2f} ms | System Status: {risk_result['overall_status']}")
    logger.info(f"Safety Rationale: {risk_result['explanation']}")

    save_path = output_override or args.save_output
    if save_path:
        if os.path.isdir(save_path):
            save_path = InputHandler.get_suggested_output_path(image_path, save_path)
        os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
        cv2.imwrite(save_path, annotated)
        logger.info(f"Saved annotated image to: '{save_path}'")

    if not args.headless:
        if getattr(args, "fit_window", False):
            display_frame, _ = fit_frame_to_display(annotated, max_display_w=1280, max_display_h=720)
        else:
            display_frame = annotated  # True to native image size
        cv2.namedWindow(config.WINDOW_NAME, cv2.WINDOW_NORMAL)
        if not getattr(args, "fit_window", False):
            cv2.resizeWindow(config.WINDOW_NAME, display_frame.shape[1], display_frame.shape[0])
        cv2.imshow(config.WINDOW_NAME, display_frame)
        logger.info("Image displayed. Press 'q'/ESC to close, 's' to save screenshot.")
        while True:
            key = cv2.waitKey(50) & 0xFF
            if key == ord('s') or key == ord('S'):
                sc_path = os.path.join(config.SCREENSHOTS_DIR, f"screenshot_{int(time.time())}.png")
                cv2.imwrite(sc_path, annotated)
                logger.info(f"Saved screenshot to '{sc_path}'")
            elif key == ord('q') or key == 27 or key == ord(' '):
                break
        cv2.destroyAllWindows()

    return {
        "file": image_path,
        "status": risk_result["overall_status"],
        "detections_count": len(detections),
        "latency_ms": total_ms
    }


def process_video(
    source_val: Union[int, str],
    detector: YOLO26Detector,
    lane_detector: LaneDetector,
    road_detector: Optional[RoadDetector],
    road_segmenter: Optional[RoadSegmenter],
    divider_detector: Optional[RoadDividerDetector],
    intersection_detector: Optional[IntersectionDetector],
    damage_detector: Optional[RoadDamageDetector],
    roadside_detector: RoadsideDetector,
    depth_estimator: Optional[DepthEstimator],
    tracker: MultiObjectTracker,
    traffic_recognizer: TrafficRecognizer,
    proximity_estimator: ProximityEstimator,
    navigation_corridor: NavigationCorridor,
    risk_assessor: RiskAssessor,
    visualizer: DashboardVisualizer,
    args: argparse.Namespace,
    output_override: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Processes live video stream or video file."""
    logger.info(f"Opening video source: '{source_val}'")
    cap = cv2.VideoCapture(source_val)

    if not cap.isOpened():
        logger.warning(f"Unable to open video source '{source_val}'.")
        fallback_candidates = [
            os.path.join(config.DATA_DIR, "videos", "sample3.mp4"),
            os.path.join(config.DATA_DIR, "videos", "sample2.mp4"),
            os.path.join(config.DATA_DIR, "videos", "sample1.mp4"),
            os.path.join(config.DATA_DIR, "videos", "sample.mp4")
        ]
        found_fallback = False
        for cand in fallback_candidates:
            if os.path.exists(cand):
                logger.info(f"Automatically falling back to sample video: '{cand}'")
                cap = cv2.VideoCapture(cand)
                if cap.isOpened():
                    found_fallback = True
                    source_val = cand
                    break

        if not found_fallback:
            logger.error("Error: Could not open specified source and no fallback sample video found.")
            return None

    raw_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    raw_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_in = cap.get(cv2.CAP_PROP_FPS)
    if fps_in <= 0 or fps_in != fps_in:
        fps_in = 30.0

    w, h = raw_w, raw_h
    do_resize = False
    if args.resize_to and raw_w > args.resize_to:
        w = int(args.resize_to)
        h = int(raw_h * (w / float(raw_w)))
        do_resize = True
        logger.info(f"Downscaling video from native {raw_w}x{raw_h} to {w}x{h} for high FPS processing.")
    else:
        logger.info(f"Video opened. Native Resolution: {w}x{h} @ {fps_in:.1f} FPS target.")

    save_path = output_override or args.save_output
    writer = None
    if save_path:
        if os.path.isdir(save_path):
            save_path = InputHandler.get_suggested_output_path(str(source_val), save_path)
        writer, codec_used = create_robust_video_writer(save_path, fps_in, w, h)
        if writer is not None:
            logger.info(f"Saving output stream to: '{save_path}' (codec: {codec_used})")
        else:
            logger.warning(f"Could not initialize video writer for '{save_path}'")

    if not args.headless:
        cv2.namedWindow(config.WINDOW_NAME, cv2.WINDOW_NORMAL)
        if getattr(args, "fit_window", False):
            disp_w = min(1280, w)
            disp_h = int(disp_w * (float(h) / float(w)))
            cv2.resizeWindow(config.WINDOW_NAME, disp_w, disp_h)
        else:
            cv2.resizeWindow(config.WINDOW_NAME, w, h)

    frame_idx = 0
    total_start_time = time.perf_counter()
    prev_time = time.perf_counter()
    smooth_fps = 0.0

    is_paused = False
    step_one_frame = False
    is_fullscreen = False

    latencies_total: List[float] = []
    latencies_det: List[float] = []
    class_occurrence_summary: Dict[str, int] = {}

    last_road_info = None
    last_depth_map = None
    last_dividers = None
    last_intersections = None
    last_damages = None

    logger.info("Pipeline running. Controls: [SPACE] Pause/Resume, [.] Step Frame, [r] Rewind, [f] Fullscreen, [s] Screenshot, [q]/ESC Exit.")

    try:
        while True:
            # Interactive Playback Pause / Single-Step Handler
            if is_paused and not step_one_frame:
                key = cv2.waitKey(30) & 0xFF
                if key == ord(' ') or key == 32:
                    is_paused = False
                    logger.info("[PLAYBACK] Resumed.")
                elif key == ord('.'):
                    step_one_frame = True
                    logger.info("[PLAYBACK] Stepping 1 frame.")
                elif key == ord('r') or key == ord('R'):
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    frame_idx = 0
                    logger.info("[PLAYBACK] Rewound video to beginning.")
                elif key == ord('f') or key == ord('F'):
                    is_fullscreen = not is_fullscreen
                    cv2.setWindowProperty(
                        config.WINDOW_NAME,
                        cv2.WND_PROP_FULLSCREEN,
                        cv2.WINDOW_FULLSCREEN if is_fullscreen else cv2.WINDOW_NORMAL
                    )
                    logger.info(f"[PLAYBACK] Fullscreen: {'ON' if is_fullscreen else 'OFF'}")
                elif key == ord('s') or key == ord('S'):
                    sc_path = os.path.join(config.SCREENSHOTS_DIR, f"screenshot_{int(time.time())}.png")
                    if 'annotated' in locals() and annotated is not None:
                        cv2.imwrite(sc_path, annotated)
                        logger.info(f"Saved screenshot to '{sc_path}'")
                elif key == ord('q') or key == 27:
                    logger.info("User requested exit ('q' or ESC pressed).")
                    break
                continue

            step_one_frame = False
            ret, frame = cap.read()
            if not ret or frame is None or frame.size == 0:
                logger.info("Stream ended or frame could not be read.")
                break

            frame_idx += 1
            if args.max_frames and frame_idx > args.max_frames:
                logger.info(f"Reached specified limit of {args.max_frames} frames. Terminating.")
                break
            if args.skip_frames > 1 and (frame_idx % args.skip_frames != 0):
                continue

            if do_resize:
                frame = cv2.resize(frame, (w, h), interpolation=cv2.INTER_AREA)

            # Optional Adverse Weather & Illumination Enhancement
            weather_info = None
            if getattr(args, "enable_weather_adapt", False):
                frame, weather_info = adaptive_adverse_weather_enhancement(frame)

            t_frame_start = time.perf_counter()

            # 1. Detection & Tracking (Standard, Sliced, or Multi-Object Tracking)
            t_det_start = time.perf_counter()
            if getattr(args, "enable_sahi", False):
                detections = run_sliced_inference(
                    detector=detector,
                    frame=frame,
                    slice_height=512,
                    slice_width=512,
                    overlap_ratio=0.20,
                    iou_threshold=args.iou,
                    use_tracking=not args.no_track
                )
            elif args.no_track:
                detections = detector.detect(frame)
            else:
                detections = detector.detect_and_track(frame)
            det_ms = (time.perf_counter() - t_det_start) * 1000.0

            if not args.no_track:
                detections = tracker.update_tracks(detections, frame_idx)
                if depth_estimator and hasattr(tracker, "last_evicted_ids") and tracker.last_evicted_ids:
                    depth_estimator.purge_tracks(tracker.last_evicted_ids)

            for det in detections:
                cname = det["class_name"]
                class_occurrence_summary[cname] = class_occurrence_summary.get(cname, 0) + 1

            # 2. Road Surface & Boundary Detection (Scheduled)
            if road_detector and (args.enable_road or args.enable_seg):
                if frame_idx % config.SEGMENTATION_INTERVAL == 0 or last_road_info is None:
                    last_road_info = road_detector.detect_road(frame)

            # 3. Lane Detection
            lane_info = None
            if args.enable_lanes:
                veh_boxes = [d["bbox"] for d in detections if d.get("class_name") in ["car", "truck", "bus"]]
                lane_info = lane_detector.detect_lanes(frame, obstacle_boxes=veh_boxes)

            # 4. Monocular Depth Estimation (Scheduled)
            if depth_estimator and args.enable_depth:
                if frame_idx % config.DEPTH_INTERVAL == 0 or last_depth_map is None:
                    last_depth_map = depth_estimator.estimate_depth(frame)

            # 5. Road Dividers & Medians (Reusing single-pass semantic mask)
            if divider_detector and args.enable_dividers:
                if frame_idx % config.SEGMENTATION_INTERVAL == 0 or last_dividers is None:
                    sem_mask = last_road_info.get("semantic_class_mask") if last_road_info else None
                    last_dividers = divider_detector.detect_dividers(frame, depth_map=last_depth_map, semantic_mask=sem_mask)

            # 6. Side Roads & Intersections
            if intersection_detector and args.enable_intersections:
                if frame_idx % config.SEGMENTATION_INTERVAL == 0 or last_intersections is None:
                    drivable_m = last_road_info.get("drivable_mask") if last_road_info else None
                    last_intersections = intersection_detector.detect_intersections(frame, drivable_m)

            # 7. Navigation Corridor
            corridor_info = navigation_corridor.construct_corridor(
                frame_width=w,
                frame_height=h,
                lane_info=lane_info,
                road_info=last_road_info,
                dividers=last_dividers
            )

            # 8. Potholes & Road Damage (Scheduled with Temporal Tracker)
            if damage_detector and args.enable_damage:
                if frame_idx % config.DAMAGE_INTERVAL == 0 or last_damages is None:
                    drivable_m = last_road_info.get("drivable_mask") if last_road_info else None
                    last_damages = damage_detector.detect_damage(
                        frame, drivable_mask=drivable_m, corridor_info=corridor_info, frame_idx=frame_idx
                    )

            # Multi-head Perception Fusion & Canonical Ontology Normalization
            if getattr(args, "enable_fusion", False) or getattr(args, "enable_damage", False):
                fusion_engine = UnifiedPerceptionFusionEngine()
                detections = fusion_engine.fuse_frame_detections(
                    general_detections=detections,
                    road_damages=last_damages,
                    source_tag=args.model
                )

            # 9. Roadside Object Classification
            drivable_m = last_road_info.get("drivable_mask") if last_road_info else None
            roadside_detector.classify_roadside_objects(detections, drivable_m, corridor_info, w, h)

            # 10. Traffic Elements Analysis
            if not args.no_traffic:
                detections = traffic_recognizer.process_traffic_elements(frame, detections)

            # 11. Per-Object Metrics
            for det in detections:
                in_corr, overlap = navigation_corridor.check_obstacle_occupancy(det["bbox"], corridor_info, w, h)
                det["in_corridor"] = in_corr
                det["corridor_overlap"] = overlap

                d_val, d_trend = depth_estimator.extract_object_depth(
                    last_depth_map, det["bbox"], det.get("track_id")
                ) if depth_estimator else (None, "unavailable")
                det["depth_m"] = d_val
                det["depth_trend"] = d_trend

                prox, area_ratio = proximity_estimator.estimate_proximity(
                    det["bbox"], w, h, depth_val=d_val, track_id=det.get("track_id")
                )
                det["proximity"] = prox
                det["area_ratio"] = area_ratio

            # 11.5 Blocked Lane Intelligence Evaluation
            blocked_lane_intel = BlockedLaneIntelligence()
            ego_poly = (corridor_info.get("corridor_polygon") or corridor_info.get("polygon")) if corridor_info else None
            blocked_ev = blocked_lane_intel.evaluate_lane_blockage(
                detections=detections,
                ego_corridor_polygon=ego_poly,
                frame_width=w,
                frame_height=h,
                road_damages=last_damages
            )

            # 12. Multi-Hazard Safety Risk Assessment
            tl_state = next((d.get("traffic_light_state") for d in detections if d.get("traffic_light_state")), None)
            dep_stat = lane_info.get("departure_status") if lane_info else None
            risk_result = risk_assessor.assess_frame_risk(
                detections=detections,
                traffic_light_state=tl_state,
                road_damages=last_damages,
                dividers=last_dividers,
                intersection_info=last_intersections,
                lane_departure_status=dep_stat,
                blocked_lane_event=blocked_ev,
                weather_condition=weather_info.get("condition_tag") if weather_info else None
            )

            # Timing & FPS
            t_frame_end = time.perf_counter()
            frame_duration = t_frame_end - prev_time
            prev_time = t_frame_end

            curr_fps = 1.0 / max(0.001, frame_duration)
            smooth_fps = (0.85 * smooth_fps) + (0.15 * curr_fps) if smooth_fps > 0 else curr_fps

            total_ms = (t_frame_end - t_frame_start) * 1000.0
            latencies_total.append(total_ms)
            latencies_det.append(det_ms)

            source_ts_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
            if source_ts_ms <= 0:
                source_ts_ms = (frame_idx / max(1.0, fps_in)) * 1000.0

            perf = {
                "fps": smooth_fps,
                "total_ms": total_ms,
                "det_ms": det_ms,
                "frame_id": frame_idx,
                "source_timestamp_ms": source_ts_ms,
                "completion_timestamp": time.time(),
                "result_age_ms": total_ms,
                "weather": weather_info.get("condition_tag", "CLEAR_DAY") if weather_info else None
            }

            # 13. Render Multi-Layer Perception HUD
            annotated = visualizer.render(
                frame=frame,
                risk_result=risk_result,
                lane_info=lane_info,
                road_info=last_road_info,
                dividers=last_dividers,
                intersection_info=last_intersections,
                road_damages=last_damages,
                corridor_info=corridor_info,
                perf_metrics=perf,
                model_name=args.model,
                device_desc=detector.manager.hardware_desc
            )

            if writer is not None:
                writer.write(annotated)

            if not args.headless:
                if getattr(args, "fit_window", False):
                    display_frame, _ = fit_frame_to_display(annotated, max_display_w=1280, max_display_h=720)
                else:
                    display_frame = annotated  # True to native video size
                cv2.imshow(config.WINDOW_NAME, display_frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:
                    logger.info("User requested exit ('q' or ESC pressed).")
                    break
                elif key == ord(' ') or key == 32:
                    is_paused = True
                    logger.info("[PLAYBACK] Paused. Press SPACE to resume, '.' to step, 'r' to rewind.")
                elif key == ord('.'):
                    is_paused = True
                    step_one_frame = True
                elif key == ord('r') or key == ord('R'):
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    frame_idx = 0
                    logger.info("[PLAYBACK] Rewound video to beginning.")
                elif key == ord('f') or key == ord('F'):
                    is_fullscreen = not is_fullscreen
                    cv2.setWindowProperty(
                        config.WINDOW_NAME,
                        cv2.WND_PROP_FULLSCREEN,
                        cv2.WINDOW_FULLSCREEN if is_fullscreen else cv2.WINDOW_NORMAL
                    )
                    logger.info(f"[PLAYBACK] Fullscreen: {'ON' if is_fullscreen else 'OFF'}")
                elif key == ord('s') or key == ord('S'):
                    sc_path = os.path.join(config.SCREENSHOTS_DIR, f"screenshot_{int(time.time())}.png")
                    cv2.imwrite(sc_path, annotated)
                    logger.info(f"Saved screenshot to '{sc_path}'")

    finally:
        cap.release()
        if writer is not None:
            writer.release()
        cv2.destroyAllWindows()

        elapsed_sec = time.perf_counter() - total_start_time
        avg_fps = frame_idx / max(0.001, elapsed_sec)
        avg_lat = float(np.mean(latencies_total)) if latencies_total else 0.0
        med_lat = float(np.median(latencies_total)) if latencies_total else 0.0
        p95_lat = float(np.percentile(latencies_total, 95)) if latencies_total else 0.0
        avg_det_ms = float(np.mean(latencies_det)) if latencies_det else 0.0

        print("\n" + "=" * 68)
        print("    AUTONOMOUS PERCEPTION SYSTEM [YOLO26] - BENCHMARK REPORT")
        print("=" * 68)
        print(f" Deep Learning Model   : {detector.model_name}")
        print(f" Execution Hardware    : {detector.manager.hardware_desc}")
        print(f" Processed Resolution  : {w}x{h}")
        print(f" Total Frames Run      : {frame_idx}")
        print(f" Total Elapsed Time    : {elapsed_sec:.2f} seconds")
        print(f" Average Processing FPS: {avg_fps:.2f} FPS")
        print(f" Latency (Mean)        : {avg_lat:.2f} ms")
        print(f" Latency (Median, P50) : {med_lat:.2f} ms")
        print(f" Latency (95th Pct)    : {p95_lat:.2f} ms")
        print(f" Detection Engine Mean : {avg_det_ms:.2f} ms")
        print("-" * 68)
        print(" Detected Obstacle Frequency Breakdown:")
        if class_occurrence_summary:
            for cname, cnt in sorted(class_occurrence_summary.items(), key=lambda x: -x[1]):
                print(f"   • {cname.capitalize():<18}: {cnt:>5} occurrences")
        else:
            print("   • No obstacles detected during stream.")
        print("=" * 68)
        print(" TECHNICAL HONESTY & ETHICAL ACADEMIC STATEMENT:")
        print(" 1. Proximity is evaluated using 2D screen occupancy and monocular depth.")
        print("    It is NOT a replacement for certified 3D automotive LiDAR rangefinding.")
        print(" 2. Safety states (SAFE / CAUTION / STOP) are rule-based perception metrics,")
        print("    not an ISO-26262 certified autonomous vehicle brake controller.")
        print("=" * 68 + "\n")

    return {
        "file": str(source_val),
        "frames": frame_idx,
        "avg_fps": avg_fps,
        "mean_latency_ms": avg_lat,
        "total_time_sec": elapsed_sec
    }


def main() -> None:
    """Application main entry point with Universal Input Resolver."""
    args = parse_arguments()

    print("\n" + "=" * 68)
    print(" Deep Learning Real-Time Object Detection for Autonomous Navigation")
    print(" Autonomous Driving Perception Prototype [YOLO26 Upgrade]")
    print("=" * 68)

    # 1. Initialize Shared Model Manager & Hardware Check
    model_manager = ModelManager(device=args.device)
    print(f"[HARDWARE] {model_manager.hardware_desc}")
    print(f"[MODEL]    Primary YOLO26 Checkpoint: {args.model}")

    # 2. Initialize YOLO26 Detector
    detector = YOLO26Detector(
        model_name=args.model,
        model_manager=model_manager,
        conf_threshold=args.conf,
        iou_threshold=args.iou,
        imgsz=args.imgsz,
        device=args.device
    )

    # 3. Initialize Perception Components
    lane_detector = LaneDetector()
    road_detector = RoadDetector(model_manager=model_manager, device=args.device) if (args.enable_road or args.enable_seg) else None
    road_segmenter = RoadSegmenter(model_manager=model_manager, device=args.device) if args.enable_seg else None
    divider_detector = RoadDividerDetector(model_manager=model_manager, device=args.device) if args.enable_dividers else None
    intersection_detector = IntersectionDetector() if args.enable_intersections else None
    damage_detector = RoadDamageDetector(model_manager=model_manager, device=args.device) if args.enable_damage else None
    roadside_detector = RoadsideDetector()
    depth_estimator = DepthEstimator(model_manager=model_manager, device=args.device) if args.enable_depth else None
    tracker = MultiObjectTracker()
    traffic_recognizer = TrafficRecognizer()
    proximity_estimator = ProximityEstimator()
    navigation_corridor = NavigationCorridor()
    risk_assessor = RiskAssessor()

    # 4. Initialize Dashboard Visualizer
    visualizer = DashboardVisualizer(
        show_corridor=not args.no_corridor,
        show_lanes=args.enable_lanes,
        show_road=args.enable_road or args.enable_seg,
        show_dividers=args.enable_dividers,
        show_intersections=args.enable_intersections,
        show_damage=args.enable_damage,
        show_traffic=not args.no_traffic,
        show_hud=not args.no_hud,
        show_bev=not args.no_bev
    )

    # 5. Resolve Universal Input Source
    source_kind, source_val, desc = InputHandler.resolve(args.source)
    print(f"[SOURCE]   {desc}")

    # 6. Dispatch based on resolved input type
    if source_kind == SourceKind.IMAGE:
        process_image(
            image_path=str(source_val),
            detector=detector,
            lane_detector=lane_detector,
            road_detector=road_detector,
            road_segmenter=road_segmenter,
            divider_detector=divider_detector,
            intersection_detector=intersection_detector,
            damage_detector=damage_detector,
            roadside_detector=roadside_detector,
            depth_estimator=depth_estimator,
            traffic_recognizer=traffic_recognizer,
            proximity_estimator=proximity_estimator,
            navigation_corridor=navigation_corridor,
            risk_assessor=risk_assessor,
            visualizer=visualizer,
            args=args
        )

    elif source_kind in (SourceKind.VIDEO, SourceKind.WEBCAM, SourceKind.STREAM):
        process_video(
            source_val=source_val,
            detector=detector,
            lane_detector=lane_detector,
            road_detector=road_detector,
            road_segmenter=road_segmenter,
            divider_detector=divider_detector,
            intersection_detector=intersection_detector,
            damage_detector=damage_detector,
            roadside_detector=roadside_detector,
            depth_estimator=depth_estimator,
            tracker=tracker,
            traffic_recognizer=traffic_recognizer,
            proximity_estimator=proximity_estimator,
            navigation_corridor=navigation_corridor,
            risk_assessor=risk_assessor,
            visualizer=visualizer,
            args=args
        )

    elif source_kind in (SourceKind.BATCH_IMAGES, SourceKind.BATCH_VIDEOS, SourceKind.BATCH_MIXED):
        batch_files: List[str] = source_val  # type: ignore
        if not batch_files:
            logger.error("No valid media files found in specified batch source.")
            return

        print(f"\n[BATCH] Processing {len(batch_files)} items from batch source...")
        results_summary: List[Dict[str, Any]] = []

        out_dir = args.save_output or config.DEMO_OUTPUT_DIR
        os.makedirs(out_dir, exist_ok=True)

        for idx, fpath in enumerate(batch_files, 1):
            print(f"\n--- Batch Item [{idx}/{len(batch_files)}]: {os.path.basename(fpath)} ---")
            f_kind, _, _ = InputHandler.resolve(fpath)
            out_file = InputHandler.get_suggested_output_path(fpath, out_dir)

            if f_kind == SourceKind.IMAGE:
                res = process_image(
                    image_path=fpath,
                    detector=detector,
                    lane_detector=lane_detector,
                    road_detector=road_detector,
                    road_segmenter=road_segmenter,
                    divider_detector=divider_detector,
                    intersection_detector=intersection_detector,
                    damage_detector=damage_detector,
                    roadside_detector=roadside_detector,
                    depth_estimator=depth_estimator,
                    traffic_recognizer=traffic_recognizer,
                    proximity_estimator=proximity_estimator,
                    navigation_corridor=navigation_corridor,
                    risk_assessor=risk_assessor,
                    visualizer=visualizer,
                    args=args,
                    output_override=out_file
                )
            else:
                res = process_video(
                    source_val=fpath,
                    detector=detector,
                    lane_detector=lane_detector,
                    road_detector=road_detector,
                    road_segmenter=road_segmenter,
                    divider_detector=divider_detector,
                    intersection_detector=intersection_detector,
                    damage_detector=damage_detector,
                    roadside_detector=roadside_detector,
                    depth_estimator=depth_estimator,
                    tracker=tracker,
                    traffic_recognizer=traffic_recognizer,
                    proximity_estimator=proximity_estimator,
                    navigation_corridor=navigation_corridor,
                    risk_assessor=risk_assessor,
                    visualizer=visualizer,
                    args=args,
                    output_override=out_file
                )
            if res:
                results_summary.append(res)

        print("\n" + "=" * 68)
        print("          BATCH PROCESSING COMPLETE - SUMMARY")
        print("=" * 68)
        print(f" Total files processed: {len(results_summary)}")
        print(f" All annotated outputs written to: {out_dir}")
        print("=" * 68 + "\n")

    else:
        logger.error(f"Unrecognised input source: {args.source}. Use --help to view options.")


if __name__ == "__main__":
    main()
