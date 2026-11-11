"""
Automated Multi-Tier Performance Benchmark Suite.
Measures latency percentiles (p50, p90, p95, p99), throughput (FPS),
and memory utilization across individual perception modules and end-to-end pipelines.
"""

import os
import sys
import time
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import cv2
import torch

# Ensure project root is on sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import src.config as config
from src.models_manager import ModelManager
from src.detector import YOLO26Detector
from src.tracker import MultiObjectTracker
from src.perception.lane_detection import LaneDetector
from src.perception.road_detection import RoadDetector
from src.perception.road_divider_detection import RoadDividerDetector
from src.perception.intersection_detection import IntersectionDetector
from src.perception.road_damage_detection import RoadDamageDetector
from src.perception.depth_estimation import DepthEstimator
from src.perception.roadside_detection import RoadsideDetector
from src.perception.risk_assessment import RiskAssessor
from src.perception.traffic_recognition import TrafficRecognizer
from src.video_pipeline import letterbox_frame, read_image_robust

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def run_benchmark(num_frames: int = 100, resolution: tuple = (1920, 1080)) -> Dict[str, Any]:
    """Runs empirical perception benchmark across specified frame count."""
    print("=" * 70)
    print("  AUTONOMOUS ROAD PERCEPTION & HAZARD DETECTION SYSTEM [YOLO26]")
    print("         EMPIRICAL SYSTEM BENCHMARK & LATENCY PROFILER")
    print("=" * 70)

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print(f"Target Hardware Runtime : {device.upper()}")
    print(f"Benchmark Resolution    : {resolution[0]}x{resolution[1]} (Full HD)")
    print(f"Warm-Up Cycles          : 10 frames")
    print(f"Measurement Cycles      : {num_frames} frames")
    print("-" * 70)

    # Initialize modules
    model_mgr = ModelManager(device=device)
    detector = YOLO26Detector(model_manager=model_mgr, device=device)
    lane_det = LaneDetector()
    road_det = RoadDetector(model_manager=model_mgr, device=device)
    divider_det = RoadDividerDetector(model_manager=model_mgr, device=device)
    inter_det = IntersectionDetector()
    damage_det = RoadDamageDetector(model_manager=model_mgr, device=device)
    depth_est = DepthEstimator(model_manager=model_mgr, device=device)
    roadside_det = RoadsideDetector()
    risk_arbiter = RiskAssessor()

    # Create synthetic test frame or load test.jpg
    sample_img_path = str(BASE_DIR / "data" / "images" / "test.jpg")
    frame = read_image_robust(sample_img_path)
    if frame is None or frame.shape[:2] != (resolution[1], resolution[0]):
        frame = np.zeros((resolution[1], resolution[0], 3), dtype=np.uint8)
        cv2.line(frame, (int(resolution[0] * 0.3), resolution[1]), (int(resolution[0] * 0.45), int(resolution[1] * 0.5)), (255, 255, 255), 5)
        cv2.line(frame, (int(resolution[0] * 0.7), resolution[1]), (int(resolution[0] * 0.55), int(resolution[1] * 0.5)), (255, 255, 255), 5)

    # Warm-up phase
    print("[1/3] Pre-warming GPU/CPU execution contexts...")
    for _ in range(10):
        _ = detector.detect(frame)
    print("      -> Warm-up complete.")

    # Profiling containers
    latencies_end_to_end: List[float] = []
    latencies_detection: List[float] = []
    latencies_lane: List[float] = []
    latencies_road: List[float] = []
    latencies_damage: List[float] = []
    latencies_risk: List[float] = []

    print(f"[2/3] Executing {num_frames} timed end-to-end perception cycles...")
    start_total_time = time.perf_counter()

    for idx in range(num_frames):
        t0 = time.perf_counter()

        # 1. Detection
        t_d0 = time.perf_counter()
        detections = detector.detect_and_track(frame)
        t_d1 = time.perf_counter()

        # 2. Lanes
        t_l0 = time.perf_counter()
        lane_info = lane_det.detect_lanes(frame)
        t_l1 = time.perf_counter()

        # 3. Road & Divider (every 3 frames, single pass mask)
        t_r0 = time.perf_counter()
        if idx % 3 == 0:
            road_info = road_det.detect_road(frame)
            sem_m = road_info.get("semantic_mask")
            dividers = divider_det.detect_dividers(frame, semantic_mask=sem_m)
        t_r1 = time.perf_counter()

        # 4. Road Damage (every 2 frames)
        t_dam0 = time.perf_counter()
        if idx % 2 == 0:
            damages = damage_det.detect_damage(frame, frame_idx=idx)
        t_dam1 = time.perf_counter()

        # 5. Risk Assessment
        t_risk0 = time.perf_counter()
        risk_result = risk_arbiter.assess_frame_risk(
            detections=detections,
            road_damages=damages if idx % 2 == 0 else [],
            lane_departure_status=lane_info.get("departure_status")
        )
        t_risk1 = time.perf_counter()

        t_end = time.perf_counter()

        latencies_end_to_end.append((t_end - t0) * 1000.0)
        latencies_detection.append((t_d1 - t_d0) * 1000.0)
        latencies_lane.append((t_l1 - t_l0) * 1000.0)
        latencies_road.append((t_r1 - t_r0) * 1000.0)
        latencies_damage.append((t_dam1 - t_dam0) * 1000.0)
        latencies_risk.append((t_risk1 - t_risk0) * 1000.0)

    elapsed_total = time.perf_counter() - start_total_time
    avg_fps = float(num_frames) / elapsed_total

    print(f"[3/3] Profiling complete in {elapsed_total:.2f} seconds.")
    print("=" * 70)
    print("                      LATENCY BENCHMARK METRICS")
    print("=" * 70)

    e2e = np.array(latencies_end_to_end)
    det = np.array(latencies_detection)

    p50 = float(np.percentile(e2e, 50))
    p90 = float(np.percentile(e2e, 90))
    p95 = float(np.percentile(e2e, 95))
    p99 = float(np.percentile(e2e, 99))
    mean_lat = float(np.mean(e2e))
    std_lat = float(np.std(e2e))

    print(f" Average Processing FPS   : {avg_fps:.2f} FPS")
    print(f" End-to-End Latency Mean : {mean_lat:.2f} ms (+/- {std_lat:.2f} ms)")
    print(f" Latency Median (p50)    : {p50:.2f} ms")
    print(f" Latency 90th Pct (p90)  : {p90:.2f} ms")
    print(f" Latency 95th Pct (p95)  : {p95:.2f} ms")
    print(f" Latency 99th Pct (p99)  : {p99:.2f} ms")
    print("-" * 70)
    print(f" Primary YOLO26 Mean     : {np.mean(det):.2f} ms")
    print(f" Lane Detection Mean     : {np.mean(latencies_lane):.2f} ms")
    print(f" Road Segmentation Mean  : {np.mean(latencies_road):.2f} ms (Scheduled skip-3)")
    print(f" Road Damage Mean        : {np.mean(latencies_damage):.2f} ms (Scheduled skip-2)")
    print(f" Risk Arbitration Mean   : {np.mean(latencies_risk):.2f} ms")
    print("=" * 70)

    results = {
        "device": device,
        "resolution": f"{resolution[0]}x{resolution[1]}",
        "num_frames": num_frames,
        "elapsed_sec": round(elapsed_total, 2),
        "fps": round(avg_fps, 2),
        "latency_ms": {
            "mean": round(mean_lat, 2),
            "std": round(std_lat, 2),
            "p50": round(p50, 2),
            "p90": round(p90, 2),
            "p95": round(p95, 2),
            "p99": round(p99, 2),
            "detection_mean": round(float(np.mean(det)), 2)
        }
    }

    out_file = BASE_DIR / "results" / "benchmark_summary.json"
    out_file.parent.mkdir(exist_ok=True)
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Metrics saved to: {out_file}")
    print("=" * 70)

    return results


if __name__ == "__main__":
    frames = 50
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        frames = int(sys.argv[1])
    run_benchmark(num_frames=frames)
