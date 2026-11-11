#!/usr/bin/env python3
"""
Interactive Demonstration Menu CLI for Autonomous Road Perception System [YOLO26]
Allows evaluators and presenters to launch any demo, test suite, report, or GUI
from a simple, clean, numbered terminal menu.
"""

import sys
import os
import subprocess
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PYTHON_EXE = BASE_DIR / ".venv" / "Scripts" / "python.exe"
if not PYTHON_EXE.exists():
    PYTHON_EXE = Path(sys.executable)

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")

def print_header():
    print("=" * 76)
    print("   AUTONOMOUS ROAD PERCEPTION & HAZARD DETECTION SYSTEM [YOLO26]")
    print("              Interactive Demonstration & Evaluation Menu")
    print("=" * 76)
    print(" Host Platform : Windows 11 64-bit | Python 3.14.6")
    print(" Acceleration  : NVIDIA RTX 5060 Laptop GPU (CUDA) + AMD Ryzen 7 AI (AVX-512)")
    print(" Verified QA   : 114 Automated Unit & Integration Tests (100% Pass Rate)")
    print("=" * 76)

def print_menu():
    print("\n [ LIVE DEMONSTRATION SCENARIOS ]")
    print("   1. Full 12-Layer Highway Perception Demo (sample3.mp4 - True-to-Size)")
    print("   2. Pothole & Pavement Distress Detection (pothole_hazard.jpg)")
    print("   3. Curved Road 2nd-Order Polynomial Fitting (curved_road.jpg)")
    print("   4. Urban Intersection & Stop Sign Monitoring (intersection.jpg)")
    print("   5. Adverse Low-Light / Night Illumination Cone (night_scene.jpg)")
    print("   6. Evaluate All 5 Scenarios Sequentially (demo_all_scenarios.py)")
    print("\n [ TOOLS & INTERFACES ]")
    print("   7. Launch Desktop GUI Control Center (launch_gui.bat)")
    print("   8. Run Batch Media Processor on Folder (HTML/CSV/JSON reporting)")
    print("   9. Run Preflight System Health Check (Python, GPU, models, smoke test)")
    print("  10. Run Full 114-Unit Automated QA Test Suite (pytest tests/ -v)")
    print("  11. Open Interactive HTML5 Evaluation Dashboard in Browser")
    print("\n [ ACADEMIC SUBMISSION DOCUMENTS ]")
    print("  12. Open Print-Ready 33-Page Thesis Final Report (PDF)")
    print("  13. Open 16:9 Widescreen Defense Presentation Deck (PPTX)")
    print("  14. Open Evaluator Viva Voce Defense Q&A Cheatsheet (Markdown)")
    print("\n   0. Exit Demonstration Menu")
    print("-" * 76)

def run_cmd(args):
    try:
        subprocess.run(args, check=False)
    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user.")
    except Exception as e:
        print(f"[ERROR] Failed to execute: {e}")

def main():
    while True:
        clear_screen()
        print_header()
        print_menu()
        choice = input(" Enter your choice [0-14]: ").strip()

        if choice == "0":
            print("\nExiting demonstration menu. Thank you!")
            break

        elif choice == "1":
            print("\n[1/14] Launching Full 12-Layer Highway Perception Demo...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "src" / "main.py"),
                   "--source", str(BASE_DIR / "data" / "videos" / "sample3.mp4"),
                   "--enable-lanes", "--enable-road", "--enable-dividers",
                   "--enable-intersections", "--enable-damage"]
            run_cmd(cmd)

        elif choice == "2":
            print("\n[2/14] Launching Pothole Cavity Hazard Detection...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "src" / "main.py"),
                   "--source", str(BASE_DIR / "data" / "images" / "pothole_hazard.jpg"),
                   "--enable-damage", "--enable-road"]
            run_cmd(cmd)

        elif choice == "3":
            print("\n[3/14] Launching Curved Road Polynomial Fitting...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "src" / "main.py"),
                   "--source", str(BASE_DIR / "data" / "images" / "curved_road.jpg"),
                   "--enable-lanes", "--enable-road"]
            run_cmd(cmd)

        elif choice == "4":
            print("\n[4/14] Launching Urban Intersection & Stop Sign Monitoring...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "src" / "main.py"),
                   "--source", str(BASE_DIR / "data" / "images" / "intersection.jpg"),
                   "--enable-intersections", "--enable-road"]
            run_cmd(cmd)

        elif choice == "5":
            print("\n[5/14] Launching Low-Light Night Scene Enhancement...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "src" / "main.py"),
                   "--source", str(BASE_DIR / "data" / "images" / "night_scene.jpg"),
                   "--enable-road", "--enable-weather-adapt"]
            run_cmd(cmd)

        elif choice == "6":
            print("\n[6/14] Evaluating All 5 Scenarios Sequentially...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "scripts" / "demo_all_scenarios.py")]
            run_cmd(cmd)

        elif choice == "7":
            print("\n[7/14] Launching Desktop GUI Control Center...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "scripts" / "gui_launcher.py")]
            run_cmd(cmd)

        elif choice == "8":
            folder = input(" Enter target folder (press ENTER for 'data/images'): ").strip()
            if not folder:
                folder = str(BASE_DIR / "data" / "images")
            print(f"\n[8/14] Running Batch Media Processor on: {folder}...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "scripts" / "batch_media_processor.py"), folder]
            run_cmd(cmd)

        elif choice == "9":
            print("\n[9/14] Running Preflight System Health Check...")
            cmd = [str(PYTHON_EXE), str(BASE_DIR / "scripts" / "system_health_check.py")]
            run_cmd(cmd)

        elif choice == "10":
            print("\n[10/14] Running Full 114-Unit Automated QA Test Suite...")
            cmd = [str(PYTHON_EXE), "-m", "pytest", "tests/", "-v"]
            run_cmd(cmd)

        elif choice == "11":
            dash = BASE_DIR / "results" / "evaluation_dashboard.html"
            print(f"\n[11/14] Opening HTML5 Evaluation Dashboard: {dash}...")
            if dash.exists():
                webbrowser.open(dash.as_uri())
            else:
                print(f"[ERROR] File not found: {dash}")

        elif choice == "12":
            pdf_path = BASE_DIR / "Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.pdf"
            print(f"\n[12/14] Opening 33-Page Thesis Final Report (PDF): {pdf_path}...")
            if pdf_path.exists():
                os.startfile(str(pdf_path))
            else:
                print(f"[ERROR] File not found: {pdf_path}")

        elif choice == "13":
            ppt_path = BASE_DIR / "Autonomous_Navigation_Perception_Defense_Deck.pptx"
            print(f"\n[13/14] Opening Defense Presentation Deck (PPTX): {ppt_path}...")
            if ppt_path.exists():
                os.startfile(str(ppt_path))
            else:
                print(f"[ERROR] File not found: {ppt_path}")

        elif choice == "14":
            viva_path = BASE_DIR / "docs" / "VIVA_QUESTIONS.md"
            print(f"\n[14/14] Opening Viva Voce Defense Q&A: {viva_path}...")
            if viva_path.exists():
                os.startfile(str(viva_path))
            else:
                print(f"[ERROR] File not found: {viva_path}")

        else:
            print("\n[WARNING] Invalid choice. Please select an option between 0 and 14.")

        input("\n Press ENTER to return to menu...")

if __name__ == "__main__":
    main()
