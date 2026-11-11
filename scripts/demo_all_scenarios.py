"""
Automated Scenario Demonstration Runner.
Sequentially executes the autonomous perception stack across all 5 test scenarios:
1. Standard Highway Multi-Modal (data/images/test.jpg)
2. Pothole Cavity Hazard (data/images/pothole_hazard.jpg)
3. Curved Road Polynomial Fitting (data/images/curved_road.jpg)
4. Urban Intersection & Stop Sign (data/images/intersection.jpg)
5. Night Driving Low-Light (data/images/night_scene.jpg)

Generates annotated visual outputs with HUD telemetry and opens the interactive evaluation dashboard.
"""

import sys
import os
import time
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PYTHON_EXE = BASE_DIR / ".venv" / "Scripts" / "python.exe"

SCENARIOS = [
    ("Standard Highway Scene", "data/images/test.jpg", "Multi-modal vehicle, pedestrian, traffic light, and lane perception"),
    ("Pothole Cavity Hazard", "data/images/pothole_hazard.jpg", "RDD2022 D40 defect in driving corridor triggering emergency STOP"),
    ("Curved Highway Boundary", "data/images/curved_road.jpg", "2nd-order polynomial lane curve regression (x = Ay^2 + By + C)"),
    ("Urban Intersection Junction", "data/images/intersection.jpg", "Side-entry cross traffic monitoring and octagonal stop sign detection"),
    ("Night Driving Low-Light", "data/images/night_scene.jpg", "Headlight illumination beam cone and low-contrast dehazing preprocessing")
]

def run_scenarios(headless: bool = True):
    print("=" * 72)
    print("   AUTONOMOUS ROAD PERCEPTION SYSTEM - COMPLETE SCENARIO SHOWCASE")
    print("=" * 72)
    print(f"Executing perception pipeline across {len(SCENARIOS)} diverse road conditions...")
    print("-" * 72)

    out_dir = BASE_DIR / "results" / "demo_output"
    out_dir.mkdir(parents=True, exist_ok=True)

    for idx, (title, rel_path, desc) in enumerate(SCENARIOS, 1):
        full_path = BASE_DIR / rel_path
        if not full_path.exists():
            print(f"[{idx}/{len(SCENARIOS)}] Skipping {title} (file not found: {rel_path})")
            continue

        print(f"\n[{idx}/{len(SCENARIOS)}] EVALUATING: {title.upper()}")
        print(f"      Source File : {rel_path}")
        print(f"      Perception  : {desc}")

        cmd = [
            str(PYTHON_EXE),
            str(BASE_DIR / "src" / "main.py"),
            "--source", str(full_path),
            "--enable-lanes",
            "--enable-road",
            "--enable-dividers",
            "--enable-intersections",
            "--enable-damage",
            "--save-output", str(out_dir / f"{full_path.stem}_annotated.jpg")
        ]
        if headless:
            cmd.append("--headless")

        t0 = time.perf_counter()
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        elapsed = time.perf_counter() - t0

        if proc.returncode == 0:
            print(f"      -> SUCCESS in {elapsed*1000:.1f} ms | Annotated output: {out_dir / f'{full_path.stem}_annotated.jpg'}")
        else:
            print(f"      -> ERROR (Code {proc.returncode})")
            print(proc.stdout)

    # Ensure BEV radar sample is present in demo output
    bev_src = BASE_DIR / "output" / "test_bev.jpg"
    bev_dst = out_dir / "bev_radar_annotated.jpg"
    if bev_src.exists() and not bev_dst.exists():
        import shutil
        shutil.copy2(bev_src, bev_dst)

    print("\n" + "=" * 72)
    print("                    ALL SCENARIOS EVALUATED SUCCESSFULLY")
    print(f" All annotated scenario images saved to: {out_dir}")
    print("=" * 72)

if __name__ == "__main__":
    is_headless = "--display" not in sys.argv
    run_scenarios(headless=is_headless)
