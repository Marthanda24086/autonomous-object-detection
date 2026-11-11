"""
Model Comparison and Benchmark Framework for ForensiRoad.
Runs identical image/video benchmarks across YOLO26n, YOLO26s, and high-resolution configurations.
Measures latency, memory usage, and detection counts.
"""

import sys
import os
import time
import psutil
import cv2
import numpy as np

# Ensure project root is on sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.models_manager import ModelManager
from src.detector import YOLO26Detector

def benchmark_models(
    test_image_path: str = "data/images/test.jpg",
    model_variants: list = ["yolo26n.pt", "yolo26s.pt"],
    resolutions: list = [640, 896],
    warmup_iters: int = 5,
    benchmark_iters: int = 20
):
    print("=" * 68)
    print("      FORENSIROAD MODEL BENCHMARK & COMPARISON FRAMEWORK")
    print("=" * 68)
    print(f"Test Image: {test_image_path}")

    frame = cv2.imread(test_image_path)
    if frame is None:
        print(f"ERROR: Cannot load test image at '{test_image_path}'. Creating synthetic test frame.")
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)

    model_mgr = ModelManager()
    results_summary = []

    for model_name in model_variants:
        for imgsz in resolutions:
            print(f"\n--- Benchmarking Model: {model_name} @ {imgsz}x{imgsz} ---")
            try:
                detector = YOLO26Detector(
                    model_name=model_name,
                    model_manager=model_mgr,
                    imgsz=imgsz,
                    conf_threshold=0.25
                )

                # Warmup
                for _ in range(warmup_iters):
                    _ = detector.detect(frame)

                latencies = []
                # Timed runs
                for _ in range(benchmark_iters):
                    t0 = time.perf_counter()
                    detections = detector.detect(frame)
                    t_diff = (time.perf_counter() - t0) * 1000.0
                    latencies.append(t_diff)

                mean_lat = float(np.mean(latencies))
                p50_lat = float(np.median(latencies))
                p95_lat = float(np.percentile(latencies, 95))
                fps = 1000.0 / mean_lat if mean_lat > 0 else 0.0

                ram_mb = psutil.Process().memory_info().rss / (1024 ** 2)

                record = {
                    "model": model_name,
                    "resolution": imgsz,
                    "mean_latency_ms": round(mean_lat, 2),
                    "p50_latency_ms": round(p50_lat, 2),
                    "p95_latency_ms": round(p95_lat, 2),
                    "fps": round(fps, 1),
                    "detections_count": len(detections),
                    "process_ram_mb": round(ram_mb, 1)
                }
                results_summary.append(record)

                print(f"   Mean Latency: {mean_lat:.2f} ms | P50: {p50_lat:.2f} ms | P95: {p95_lat:.2f} ms | FPS: {fps:.1f}")
                print(f"   Detections Count: {len(detections)} objects | Process RAM: {ram_mb:.1f} MB")

            except Exception as e:
                print(f"   FAILED to benchmark {model_name} @ {imgsz}: {e}")

    print("\n" + "=" * 68)
    print("                    BENCHMARK COMPARISON TABLE")
    print("=" * 68)
    print(f"{'Model':<14} | {'Res':<5} | {'Mean (ms)':<10} | {'P50 (ms)':<9} | {'FPS':<6} | {'Dets':<5} | {'RAM (MB)':<8}")
    print("-" * 68)
    for r in results_summary:
        print(f"{r['model']:<14} | {r['resolution']:<5} | {r['mean_latency_ms']:<10} | {r['p50_latency_ms']:<9} | {r['fps']:<6} | {r['detections_count']:<5} | {r['process_ram_mb']:<8}")
    print("=" * 68)

    return results_summary

if __name__ == "__main__":
    benchmark_models()
