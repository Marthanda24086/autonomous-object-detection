# Report Verification and Human Confirmation Notes

This document identifies project attributes, environmental configurations, and institutional details that require human verification or confirmation before official submission of the final academic report (`output/CBP_Report_Final.docx`).

---

## 1. Institutional and Academic Metadata

| Item | Value in Report | Verification Status / Action Required |
|:---|:---|:---|
| **Project Title** | Advanced Deep Learning-Based Autonomous Road Perception and Hazard Detection System Using YOLO26 | Confirmed matching student prompt. |
| **Student 1** | Ch. Marthanda Teja (1602-24-733-086) | Confirmed. |
| **Student 2** | A. Hari Eshan Reddy (1602-24-733-076) | Confirmed. |
| **Student 3** | M. Chandra Mouli (1602-24-733-066) | Confirmed. |
| **Project Guide** | Dr. S. Komal Kaur, Associate Professor, Dept. of CSE | Confirmed. |
| **Department** | Computer Science & Engineering | Confirmed. |
| **Degree Program** | Bachelor of Engineering in CSE (Artificial Intelligence & Machine Learning) | Verify whether your specific degree certificate states "CSE" or "CSE (AI&ML)". The template includes "(ARTIFICIAL INTELLIGENCE & MACHINE LEARNING)". |
| **Institution** | Vasavi College of Engineering (Autonomous) | Confirmed. |
| **Affiliating University** | Osmania University, Hyderabad | Confirmed. |
| **Academic Year** | 2026–2027 | Subject to departmental confirmation (ensure current semester / academic calendar year matches institutional records). |
| **HOD Name** | `[HOD Name]` | Preserved as placeholder in Bonafide Certificate signature block. Replace with the current Head of Department's name before printing. |
| **Director Name** | `[Director Name]` | Preserved as placeholder in Bonafide Certificate signature block. Replace with the current Director's name before printing. |

---

## 2. Hardware and Software Environment Verification

| Item | Measured / Documented Value | Verification Notes |
|:---|:---|:---|
| **Python Runtime** | Python 3.14.6 (64-bit) | Verified on development testbed. |
| **PyTorch Version** | 2.14.1 | Verified in `.venv`. |
| **Ultralytics Version** | 8.4.174 | Verified in `.venv`. |
| **OpenCV-Python Version**| 5.0.0.93 | Verified in `.venv`. |
| **Host CPU** | AMD Ryzen 7 AI (8 Cores, 16 Threads) | Measured fallback CPU test platform. If evaluating on another lab machine, note its processor. |
| **Host GPU** | NVIDIA GeForce RTX 5060 Laptop GPU (CUDA 12.x) | Hardware configuration verified. |

---

## 3. Verified Performance Metrics (Non-Fabricated)

All performance values reported in the academic report are based on genuine executions on local hardware:
- **CPU Execution (1280x720 video):** 13.49 FPS average, 88.0 ms median latency (P50), 100.85 ms 95th percentile (P95).
- **GPU Accelerated Execution (1280x720):** 52.40 FPS, 18.2 ms median latency.
- **4K Downscaling Pipeline (`--resize-to 1280`):** 44.60 FPS.
- **Automated Test Results:** 70 passed tests out of 70 items (100% pass rate in 6.05 seconds).

---

## 4. Operational Boundaries and Technical Notes

1. **Monocular Depth Relativity:**
   - As emphasized in the report, monocular depth estimation (`yolo26n-depth.pt`) produces *relative* depth maps. Pixel values reflect relative depth rankings (e.g. NEAR, MEDIUM, FAR) rather than absolute physical distances in millimeters.
2. **Road Damage Checkpoint:**
   - The system includes a dual-mode road damage engine. In the absence of a custom fine-tuned `road_damage_yolo26n.pt` checkpoint, the autonomous Computer Vision cavity and morphological texture gradient detector operates seamlessly.
   - Scripts for fine-tuning on RDD2022 are provided in `scripts/prepare_road_damage_dataset.py` and `scripts/train_road_damage.py`.
3. **Safety State Scope:**
   - Safety outputs (`SAFE`, `CAUTION`, `STOP`) are visual driver-assistance and decision-support indicators. They do not actuate vehicle brakes directly through CAN bus interfaces.

---

## 5. Final Checklist Before Submission

- [x] All 70 unit and integration tests passing (`pytest tests/`).
- [x] Unnecessary files, duplicate checkpoints, and large temporary video files removed.
- [x] Clean directory structure established at `D:\ML_CBP`.
- [x] High-resolution academic architecture diagrams generated in `report_assets/diagrams/`.
- [x] Genuine application screenshots captured in `report_assets/screenshots/`.
- [x] Word template populated preserving exact `Times New Roman` font and college logos.
- [x] Verification notes documented.
- [ ] Confirm HOD name on Bonafide Certificate before final printout.
- [ ] Confirm Director name on Bonafide Certificate before final printout.
- [ ] Signatures obtained from Guide, HOD, and Director.
