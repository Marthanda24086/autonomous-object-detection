#!/usr/bin/env python3
"""
Academic Submission Packaging Utility for Autonomous Road Perception System.
Packages final reports, presentation slides, dashboards, diagrams, and evaluation
results into a single clean ZIP archive in output/ for university submission.
"""

import os
import sys
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ARCHIVE_PATH = OUTPUT_DIR / "Autonomous_Road_Perception_Academic_Submission_Package.zip"

FILES_TO_PACKAGE = [
    # Primary Academic Deliverables
    ("Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.pdf", "Thesis_Final_Report.pdf"),
    ("Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.docx", "Thesis_Final_Report.docx"),
    ("Autonomous_Navigation_Perception_Defense_Deck.pptx", "Defense_Presentation_Deck.pptx"),
    ("QUICK_START.md", "QUICK_START.md"),
    ("README.md", "README.md"),
    
    # Guides & Scripts
    ("docs/VIVA_QUESTIONS.md", "docs/VIVA_QUESTIONS.md"),
    ("docs/DEMO_SCRIPT.md", "docs/DEMO_SCRIPT.md"),
    ("docs/FINAL_VALIDATION_REPORT.md", "docs/FINAL_VALIDATION_REPORT.md"),
    ("docs/OPTIMIZATION_AUDIT.md", "docs/OPTIMIZATION_AUDIT.md"),
    
    # Dashboards & Reports
    ("results/evaluation_dashboard.html", "results/evaluation_dashboard.html"),
    ("results/batch_output/report.html", "results/batch_report.html"),
    ("results/batch_output/summary.csv", "results/batch_summary.csv"),
    ("results/benchmark_summary.json", "results/benchmark_summary.json"),
]

DIRECTORIES_TO_PACKAGE = [
    ("report_assets/diagrams", "report_assets/diagrams"),
    ("report_assets/screenshots", "report_assets/screenshots"),
    ("results/demo_output", "results/demo_output"),
]

def create_submission_package():
    print("=" * 68)
    print("   CREATING ACADEMIC SUBMISSION ARCHIVE (.ZIP)")
    print("=" * 68)

    if ARCHIVE_PATH.exists():
        ARCHIVE_PATH.unlink()

    with zipfile.ZipFile(ARCHIVE_PATH, "w", zipfile.ZIP_DEFLATED) as zipf:
        # Add discrete files
        for rel_src, arcname in FILES_TO_PACKAGE:
            src_path = BASE_DIR / rel_src
            if src_path.exists():
                zipf.write(src_path, arcname)
                print(f" [OK] Added: {arcname}")
            else:
                print(f" [SKIP] Not found: {rel_src}")

        # Add directory contents
        for rel_dir, arc_prefix in DIRECTORIES_TO_PACKAGE:
            dir_path = BASE_DIR / rel_dir
            if dir_path.exists():
                for f in dir_path.glob("*.*"):
                    if f.name != ".gitkeep":
                        arc_file = f"{arc_prefix}/{f.name}"
                        zipf.write(f, arc_file)
                        print(f" [OK] Added: {arc_file}")

    size_mb = ARCHIVE_PATH.stat().st_size / (1024 * 1024)
    print("=" * 68)
    print(" SUBMISSION ARCHIVE CREATED SUCCESSFULLY!")
    print(f" Output File : {ARCHIVE_PATH}")
    print(f" File Size   : {size_mb:.2f} MB")
    print("=" * 68)

if __name__ == "__main__":
    create_submission_package()
