"""
Batch Media Processor & Interactive Report Generator for Autonomous Perception System.

Ingests an entire directory of mixed videos and photos, executes the 12-layer perception stack,
and exports:
1. Annotated media outputs to results/batch_output/
2. Structured JSON telemetry summary: results/batch_output/summary.json
3. CSV analysis log: results/batch_output/summary.csv
4. Standalone, interactive HTML report: results/batch_output/report.html
"""

import sys
import os
import time
import json
import csv
import subprocess
import webbrowser
from pathlib import Path
from typing import List, Dict, Any

BASE_DIR = Path(__file__).resolve().parent.parent
PYTHON_EXE = BASE_DIR / ".venv" / "Scripts" / "python.exe"
if not PYTHON_EXE.exists():
    PYTHON_EXE = Path(sys.executable)

sys.path.insert(0, str(BASE_DIR))
from src.input_handler import InputHandler, SourceKind
from src.video_pipeline import read_image_robust
import numpy as np


def generate_batch_html_report(results: List[Dict[str, Any]], out_dir: Path) -> Path:
    """Builds a dark-themed HTML report displaying cards, thumbnails, KPIs and rationales."""
    html_path = out_dir / "report.html"
    total_files = len(results)
    safe_cnt = sum(1 for r in results if r.get("status") == "SAFE")
    caution_cnt = sum(1 for r in results if r.get("status") == "CAUTION")
    stop_cnt = sum(1 for r in results if r.get("status") == "STOP")
    avg_lat = float(np.mean([r.get("latency_ms", 0) for r in results])) if results else 0.0

    cards_html = []
    for r in results:
        status = r.get("status", "SAFE")
        status_color = "#10b981" if status == "SAFE" else ("#f59e0b" if status == "CAUTION" else "#ef4444")
        img_rel = r.get("annotated_rel", "")
        detections_count = r.get("detections_count", 0)

        card = f"""
        <div class="card">
          <div class="card-img-wrap">
            <img src="{img_rel}" alt="{r['filename']}">
            <span class="badge" style="background: {status_color};">{status}</span>
          </div>
          <div class="card-body">
            <h3>{r['filename']}</h3>
            <p class="meta"><strong>Type:</strong> {r['type']} | <strong>Resolution:</strong> {r['width']}x{r['height']} | <strong>Latency:</strong> {r['latency_ms']:.1f} ms</p>
            <p class="meta"><strong>Obstacles Detected:</strong> {detections_count}</p>
            <div class="rationale"><strong>Safety Rationale:</strong> {r.get('rationale', 'Active corridor navigation evaluated')}</div>
          </div>
        </div>
        """
        cards_html.append(card)

    cards_joined = "\n".join(cards_html)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Autonomous Perception - Batch Evaluation Report</title>
  <style>
    :root {{ --bg: #090d16; --card: #131b2e; --border: #334155; --text: #f8fafc; --muted: #94a3b8; --cyan: #06b6d4; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    body {{ background: var(--bg); color: var(--text); padding: 32px 40px; }}
    header {{ border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 24px; }}
    h1 {{ font-size: 24px; color: #fff; margin-bottom: 6px; }}
    .subtitle {{ color: var(--muted); font-size: 14px; }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 28px; }}
    .kpi-box {{ background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 16px; text-align: center; }}
    .kpi-val {{ font-size: 28px; font-weight: 800; color: var(--cyan); }}
    .kpi-lbl {{ font-size: 13px; color: var(--muted); margin-top: 4px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 20px; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }}
    .card-img-wrap {{ position: relative; height: 200px; background: #000; }}
    .card-img-wrap img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .badge {{ position: absolute; top: 10px; right: 10px; padding: 4px 10px; font-size: 11px; font-weight: 700; color: #000; border-radius: 6px; }}
    .card-body {{ padding: 16px; }}
    .card-body h3 {{ font-size: 16px; color: #fff; margin-bottom: 8px; word-break: break-all; }}
    .meta {{ font-size: 13px; color: var(--muted); margin-bottom: 6px; }}
    .rationale {{ margin-top: 8px; padding: 8px 10px; background: rgba(0,0,0,0.3); border-radius: 6px; font-size: 12px; color: #e2e8f0; }}
  </style>
</head>
<body>
  <header>
    <h1>Autonomous Road Perception System [YOLO26] - Batch Run Report</h1>
    <div class="subtitle">Complete Multi-Modal Perception & Hazard Arbitration Across Batch Dataset</div>
  </header>

  <div class="kpis">
    <div class="kpi-box"><div class="kpi-val">{total_files}</div><div class="kpi-lbl">Total Media Evaluated</div></div>
    <div class="kpi-box"><div class="kpi-val" style="color: #10b981;">{safe_cnt}</div><div class="kpi-lbl">SAFE Status Count</div></div>
    <div class="kpi-box"><div class="kpi-val" style="color: #f59e0b;">{caution_cnt}</div><div class="kpi-lbl">CAUTION Status Count</div></div>
    <div class="kpi-box"><div class="kpi-val" style="color: #ef4444;">{stop_cnt}</div><div class="kpi-lbl">STOP Hazard Count</div></div>
    <div class="kpi-box"><div class="kpi-val">{avg_lat:.1f} ms</div><div class="kpi-lbl">Mean Latency</div></div>
  </div>

  <div class="grid">
    {cards_joined}
  </div>
</body>
</html>"""

    html_path.write_text(html_content, encoding="utf-8")
    return html_path


def run_batch_pipeline(target_dir: str, max_video_frames: int = 15) -> None:
    """Executes the full perception pipeline over an entire directory of media."""
    src_path = Path(target_dir)
    if not src_path.exists():
        print(f"[ERROR] Source folder does not exist: {target_dir}")
        return

    out_dir = BASE_DIR / "results" / "batch_output"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("  AUTONOMOUS ROAD PERCEPTION SYSTEM - BATCH DATASET PROCESSOR")
    print("=" * 72)
    print(f" Source Directory : {src_path.resolve()}")
    print(f" Output Directory : {out_dir.resolve()}")
    print("-" * 72)

    # Discover media items
    items = sorted([p for p in src_path.glob("*") if p.is_file() and not p.name.startswith(".")])
    results = []

    for idx, item in enumerate(items, 1):
        kind, _, _ = InputHandler.resolve(str(item))
        if kind not in (SourceKind.IMAGE, SourceKind.VIDEO):
            continue

        print(f"\n[{idx}/{len(items)}] PROCESSING: {item.name}")
        out_target = out_dir / f"annotated_{item.stem}{'.jpg' if kind == SourceKind.IMAGE else '.mp4'}"

        cmd = [
            str(PYTHON_EXE),
            str(BASE_DIR / "src" / "main.py"),
            "--source", str(item),
            "--enable-lanes",
            "--enable-road",
            "--enable-dividers",
            "--enable-intersections",
            "--enable-damage",
            "--headless",
            "--save-output", str(out_target)
        ]
        if kind == SourceKind.VIDEO:
            cmd.extend(["--max-frames", str(max_video_frames)])

        t0 = time.perf_counter()
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        output_txt = proc.stdout or ""
        status = "SAFE"
        if "System Status: STOP" in output_txt or "EMERGENCY STOP" in output_txt:
            status = "STOP"
        elif "System Status: CAUTION" in output_txt or "CAUTION" in output_txt:
            status = "CAUTION"

        rationale = "Normal lane and corridor telemetry"
        for line in output_txt.splitlines():
            if "Safety Rationale:" in line:
                rationale = line.split("Safety Rationale:", 1)[1].strip()
                break

        w, h = 1280, 720
        if kind == SourceKind.IMAGE:
            img = read_image_robust(str(item))
            if img is not None:
                h, w = img.shape[:2]

        res_entry = {
            "filename": item.name,
            "type": "IMAGE" if kind == SourceKind.IMAGE else "VIDEO",
            "width": w,
            "height": h,
            "status": status,
            "rationale": rationale,
            "latency_ms": elapsed_ms,
            "annotated_path": str(out_target),
            "annotated_rel": out_target.name,
            "detections_count": output_txt.count("occurrences")
        }
        results.append(res_entry)
        print(f"      -> {res_entry['status']} ({elapsed_ms:.1f} ms) | {res_entry['rationale']}")

    # Export JSON and CSV
    json_path = out_dir / "summary.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    csv_path = out_dir / "summary.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Filename", "Type", "Resolution", "Status", "Latency_MS", "Safety_Rationale", "Detections_Count"])
        for r in results:
            writer.writerow([r["filename"], r["type"], f"{r['width']}x{r['height']}", r["status"], f"{r['latency_ms']:.2f}", r["rationale"], r.get("detections_count", 0)])

    # Export Interactive HTML report
    html_path = generate_batch_html_report(results, out_dir)

    print("\n" + "=" * 72)
    print("                    BATCH PROCESSING COMPLETE")
    print(f" Processed Media Count : {len(results)}")
    print(f" Summary JSON          : {json_path}")
    print(f" Summary CSV           : {csv_path}")
    print(f" HTML Visual Report    : {html_path}")
    print("=" * 72)

    try:
        webbrowser.open(html_path.as_uri())
    except Exception:
        pass


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print("Usage: python scripts/batch_media_processor.py [directory_path]")
        print("  directory_path: Folder containing videos and/or images (default: data/images)")
        return
    target = sys.argv[1] if len(sys.argv) > 1 else str(BASE_DIR / "data" / "images")
    run_batch_pipeline(target)


if __name__ == "__main__":
    main()
