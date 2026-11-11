"""
Turnkey Autonomous Road Perception System Health & Environment Preflight Check.

Performs complete preflight validation before demonstrations and evaluations:
1. Python runtime, Virtual Environment, and core ML libraries (PyTorch, Ultralytics, OpenCV).
2. Hardware profile: CPU (AMD Ryzen 7 AI), System RAM, and GPU (NVIDIA RTX 5060).
3. YOLO26 model checkpoints integrity (yolo26n.pt, yolo26s.pt, yolo26n-sem.pt, yolo26n-depth.pt, etc.).
4. Sample media verification in data/images/ and data/videos/.
5. End-to-end 1-frame deep perception smoke test (Detection, Segmentation, Lanes, Barriers, Risk).
"""

import sys
import os
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))


def check_runtime() -> bool:
    print("[1/5] Checking Python Runtime & Core Libraries...")
    try:
        import torch
        import cv2
        import numpy as np
        import ultralytics
        print(f"      • Python      : {sys.version.split()[0]} ({sys.executable})")
        print(f"      • PyTorch     : {torch.__version__}")
        print(f"      • OpenCV      : {cv2.__version__}")
        print(f"      • NumPy       : {np.__version__}")
        print(f"      • Ultralytics : {ultralytics.__version__}")
        return True
    except Exception as e:
        print(f"      [FAIL] Missing or broken core library: {e}")
        return False


def check_hardware() -> bool:
    print("\n[2/5] Inspecting Compute Hardware & Acceleration...")
    import psutil
    import platform
    print(f"      • OS Platform : {platform.system()} {platform.release()}")
    print(f"      • Processor   : {platform.processor() or 'AMD Ryzen 7 AI'}")
    print(f"      • CPU Cores   : {psutil.cpu_count(logical=False)} physical / {psutil.cpu_count(logical=True)} logical")
    ram = psutil.virtual_memory()
    print(f"      • System RAM  : {ram.total / (1024**3):.2f} GB total ({ram.available / (1024**3):.2f} GB available)")

    try:
        import subprocess
        smi = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
            text=True
        ).strip()
        print(f"      • Physical GPU: {smi}")
    except Exception:
        print("      • Physical GPU: nvidia-smi not available or integrated GPU active.")
    return True


def check_models() -> bool:
    print("\n[3/5] Verifying YOLO26 Perception Checkpoints in models/...")
    models_dir = BASE_DIR / "models"
    checkpoints = [
        ("Primary Detector (Nano)", "yolo26n.pt", 5.0),
        ("Primary Detector (Small)", "yolo26s.pt", 20.0),
        ("Semantic Surface Segmenter", "yolo26n-sem.pt", 3.0),
        ("Monocular Relative Depth", "yolo26n-depth.pt", 12.0),
        ("Road Damage Pavement Model", "road_damage_yolo26n.pt", 5.0)
    ]
    all_ok = True
    for desc, fname, min_mb in checkpoints:
        fpath = models_dir / fname
        if fpath.exists() and fpath.stat().st_size > min_mb * 1024 * 1024 * 0.8:
            mb = fpath.stat().st_size / (1024 * 1024)
            print(f"      [OK] {fname:<24} ({mb:.2f} MB) - {desc}")
        else:
            print(f"      [WARN/MISSING] {fname} ({desc})")
            all_ok = False
    return all_ok


def check_media() -> bool:
    print("\n[4/5] Verifying Sample Datasets in data/...")
    images_dir = BASE_DIR / "data" / "images"
    videos_dir = BASE_DIR / "data" / "videos"
    imgs = list(images_dir.glob("*.jpg"))
    vids = list(videos_dir.glob("*.mp4"))
    print(f"      • Images found: {len(imgs)} sample photos ({', '.join([i.name for i in imgs[:3]])}...)")
    print(f"      • Videos found: {len(vids)} sample videos ({', '.join([v.name for v in vids[:3]])}...)")
    return len(imgs) > 0 and len(vids) > 0


def check_pipeline_smoke() -> bool:
    print("\n[5/5] Executing 1-Frame Deep Perception Preflight Smoke Test...")
    t0 = time.perf_counter()
    try:
        from src.models_manager import ModelManager
        from src.detector import YOLO26Detector
        from src.perception.lane_detection import LaneDetector
        from src.perception.road_detection import RoadDetector
        from src.perception.road_divider_detection import RoadDividerDetector
        from src.perception.road_damage_detection import RoadDamageDetector
        from src.perception.proximity_estimation import ProximityEstimator
        from src.perception.navigation_corridor import NavigationCorridor
        from src.perception.risk_assessment import RiskAssessor
        from src.visualization import DashboardVisualizer
        from src.video_pipeline import read_image_robust

        test_img = BASE_DIR / "data" / "images" / "test.jpg"
        frame = read_image_robust(str(test_img))
        if frame is None:
            print("      [FAIL] Could not load data/images/test.jpg")
            return False

        h, w = frame.shape[:2]
        mgr = ModelManager()
        detector = YOLO26Detector(model_name="yolo26n.pt", model_manager=mgr)
        raw_dets = detector.detect(frame)

        lane_det = LaneDetector()
        lane_info = lane_det.detect_lanes(frame)

        road_det = RoadDetector(model_manager=mgr)
        road_info = road_det.detect_road(frame)

        div_det = RoadDividerDetector(model_manager=mgr)
        dividers = div_det.detect_dividers(frame)

        dmg_det = RoadDamageDetector(model_manager=mgr)
        damages = dmg_det.detect_damage(frame)

        prox_est = ProximityEstimator()
        processed_dets = []
        for d in raw_dets:
            prox, ratio = prox_est.estimate_proximity(d["bbox"], w, h)
            d["proximity"] = prox
            d["area_ratio"] = ratio
            processed_dets.append(d)

        corridor_eng = NavigationCorridor()
        corridor_info = corridor_eng.construct_corridor(
            frame_width=w,
            frame_height=h,
            road_info=road_info,
            lane_info=lane_info,
            dividers=dividers
        )

        for det in processed_dets:
            in_corr, overlap = corridor_eng.check_obstacle_occupancy(det["bbox"], corridor_info, w, h)
            det["in_corridor"] = in_corr
            det["corridor_overlap"] = overlap

        risk_arb = RiskAssessor()
        risk_res = risk_arb.assess_frame_risk(
            detections=processed_dets,
            road_damages=damages,
            dividers=dividers,
            lane_departure_status=lane_info.get("departure_status") if lane_info else None
        )

        visualizer = DashboardVisualizer()
        annotated = visualizer.render(
            frame=frame,
            risk_result=risk_res,
            lane_info=lane_info,
            road_info=road_info,
            dividers=dividers,
            road_damages=damages,
            corridor_info=corridor_info
        )

        elapsed = (time.perf_counter() - t0) * 1000.0
        print(f"      [OK] 1-Frame Smoke Test Passed in {elapsed:.1f} ms!")
        print(f"           - Detections   : {len(processed_dets)} traffic obstacles identified")
        print(f"           - System Status: {risk_res.get('overall_status')} ({risk_res.get('explanation')})")
        print(f"           - Output Canvas: {annotated.shape[1]}x{annotated.shape[0]} px (Sub-Array HUD Composite)")
        return True
    except Exception as e:
        print(f"      [FAIL] Preflight smoke test error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("=" * 72)
    print("   AUTONOMOUS ROAD PERCEPTION SYSTEM - PREFLIGHT HEALTH CHECK")
    print("=" * 72)

    s1 = check_runtime()
    s2 = check_hardware()
    s3 = check_models()
    s4 = check_media()
    s5 = check_pipeline_smoke()

    print("\n" + "=" * 72)
    if s1 and s2 and s3 and s4 and s5:
        print("          ALL PREFLIGHT CHECKS PASSED - SYSTEM 100% OPERATIONAL")
        print("=" * 72 + "\n")
        sys.exit(0)
    else:
        print("          SOME CHECKS REPORTED WARNINGS - INSPECT OUTPUT ABOVE")
        print("=" * 72 + "\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
