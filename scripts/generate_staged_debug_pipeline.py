"""
ForensiRoad Staged Debug Visualization Pipeline.
Saves intermediate perception outputs at each granular stage for comprehensive diagnosis:
- General 2D Object Detection Stages (1 to 8)
- Road Damage Detection Stages (1 to 7)
- Multi-Lane & Geometry Extraction Stages (1 to 13)
- Blocked-Lane & Collision Risk Stages (1 to 8)
"""

import os
import sys
from pathlib import Path
import json
import cv2
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.detector import YOLO26Detector
from src.perception.lane_detection import LaneDetector
from src.perception.road_detection import RoadDetector
from src.perception.navigation_corridor import NavigationCorridor
from src.perception.road_damage_detection import RoadDamageDetector
from src.perception.blocked_lane_intelligence import BlockedLaneIntelligence
from src.perception.risk_assessment import RiskAssessor
from src.visualization import DashboardVisualizer
import src.config as config


def run_staged_debug():
    output_base = BASE_DIR / "results" / "debug_stages"
    output_base.mkdir(parents=True, exist_ok=True)

    detector = YOLO26Detector()
    lane_det = LaneDetector()
    road_det = RoadDetector()
    corr_mod = NavigationCorridor()
    dmg_det = RoadDamageDetector()
    blocked_intel = BlockedLaneIntelligence()
    risk_assessor = RiskAssessor()
    visualizer = DashboardVisualizer()

    test_cases = [
        ("sample_frame_0000", BASE_DIR / "results" / "debug_frames" / "sample_frame_0000_raw.jpg"),
        ("sample3_frame_0000", BASE_DIR / "results" / "debug_frames" / "sample3_frame_0000_raw.jpg"),
        ("curved_road", BASE_DIR / "data" / "images" / "curved_road.jpg"),
        ("pothole_hazard", BASE_DIR / "data" / "images" / "pothole_hazard.jpg"),
    ]

    records = []

    for name, img_path in test_cases:
        if not img_path.exists():
            continue

        case_dir = output_base / name
        case_dir.mkdir(parents=True, exist_ok=True)

        frame = cv2.imread(str(img_path))
        h, w = frame.shape[:2]

        # Stage 1: Original input frame
        cv2.imwrite(str(case_dir / "01_original_frame.jpg"), frame)

        # Stage 2: General Detection Pipeline & Intermediate Dumps
        # Raw model predictions directly from Ultralytics
        model = detector.manager.get_model(detector.model_name)
        raw_res = model.predict(source=frame, conf=0.10, imgsz=config.DEFAULT_IMGSZ, verbose=False)
        raw_vis = frame.copy()
        raw_boxes_data = []

        if raw_res and len(raw_res) > 0 and raw_res[0].boxes:
            for b in raw_res[0].boxes:
                xyxy = b.xyxy[0].cpu().numpy().tolist()
                conf = float(b.conf[0].cpu().numpy())
                cls_id = int(b.cls[0].cpu().numpy())
                cname = model.names.get(cls_id, str(cls_id))
                raw_boxes_data.append({
                    "cls_id": cls_id,
                    "class_name": cname,
                    "conf": round(conf, 3),
                    "xyxy": [round(v, 1) for v in xyxy]
                })
                bx1, by1, bx2, by2 = [int(v) for v in xyxy]
                cv2.rectangle(raw_vis, (bx1, by1), (bx2, by2), (255, 100, 0), 1)
                cv2.putText(raw_vis, f"{cname} {conf:.2f}", (bx1, max(15, by1 - 5)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 100, 0), 1)
        cv2.imwrite(str(case_dir / "02_raw_detector_predictions.jpg"), raw_vis)

        # Stage 3: Detector output after calibrated thresholds & cross-class NMS
        filtered_dets = detector.detect(frame)
        filt_vis = frame.copy()
        for d in filtered_dets:
            bx1, by1, bx2, by2 = [int(v) for v in d["bbox"]]
            cv2.rectangle(filt_vis, (bx1, by1), (bx2, by2), (0, 255, 0), 2)
            cv2.putText(filt_vis, f"{d['class_name']} {d['confidence']:.2f}", (bx1, max(20, by1 - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        cv2.imwrite(str(case_dir / "03_filtered_deduplicated_detections.jpg"), filt_vis)

        # Stage 4: Lane & Road Geometry Intermediate Views
        # Canny edge & ROI
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (config.LANE_GAUSSIAN_KERNEL, config.LANE_GAUSSIAN_KERNEL), 0)
        edges = cv2.Canny(blurred, config.LANE_CANNY_LOW, config.LANE_CANNY_HIGH)
        roi_mask = np.zeros_like(edges)
        roi_vertices = np.array([[
            (int(w * 0.08), h),
            (int(w * 0.40), int(h * 0.55)),
            (int(w * 0.60), int(h * 0.55)),
            (int(w * 0.92), h)
        ]], dtype=np.int32)
        cv2.fillPoly(roi_mask, roi_vertices, 255)
        masked_edges = cv2.bitwise_and(edges, roi_mask)
        cv2.imwrite(str(case_dir / "04_lane_edges_and_roi.jpg"), masked_edges)

        lane_info = lane_det.detect_lanes(frame)
        road_info = road_det.detect_road(frame)
        corr_info = corr_mod.construct_corridor(w, h, lane_info=lane_info, road_info=road_info)

        # Draw extracted lane lines and polygon
        lane_vis = frame.copy()
        if lane_info.get("left_lane"):
            pts = np.array(lane_info["left_lane"], dtype=np.int32)
            cv2.polylines(lane_vis, [pts], False, (0, 255, 255), 3)
        if lane_info.get("right_lane"):
            pts = np.array(lane_info["right_lane"], dtype=np.int32)
            cv2.polylines(lane_vis, [pts], False, (0, 255, 255), 3)
        if lane_info.get("polygon"):
            poly = np.array(lane_info["polygon"], dtype=np.int32)
            overlay = lane_vis.copy()
            cv2.fillPoly(overlay, [poly], (0, 255, 0))
            cv2.addWeighted(overlay, 0.25, lane_vis, 0.75, 0, lane_vis)
        cv2.imwrite(str(case_dir / "05_lane_boundaries_and_corridor.jpg"), lane_vis)

        # Stage 5: Road Damage Detection Intermediate Views
        damages = dmg_det.detect_damage(frame, drivable_mask=road_info.get("drivable_mask"), corridor_info=corr_info)
        dmg_vis = frame.copy()
        for dmg in damages:
            dbx1, dby1, dbx2, dby2 = dmg["bbox"]
            color = (0, 0, 255) if dmg["damage_code"] == "D40" else (0, 165, 255)
            cv2.rectangle(dmg_vis, (dbx1, dby1), (dbx2, dby2), color, 2)
            label = f"{dmg['damage_code']} ({dmg['severity']}) {dmg['confidence']:.2f}"
            cv2.putText(dmg_vis, label, (dbx1, max(18, dby1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 2)
        cv2.imwrite(str(case_dir / "06_road_damage_detections.jpg"), dmg_vis)

        # Stage 6: Ground Contact Footprints & Lane Occupancy
        occ_vis = frame.copy()
        poly_pts = corr_info.get("corridor_polygon") or corr_info.get("polygon")
        if poly_pts is not None and len(poly_pts) >= 3:
            poly_np = np.array(poly_pts, dtype=np.int32)
            cv2.polylines(occ_vis, [poly_np], True, (0, 255, 0), 2)

        for d in filtered_dets:
            x1, y1, x2, y2 = d["bbox"]
            gx = int((x1 + x2) / 2.0)
            gy = int(y2)
            # Draw ground contact point
            cv2.circle(occ_vis, (gx, gy), 6, (0, 0, 255), -1)
            cv2.line(occ_vis, (int(x1), gy), (int(x2), gy), (255, 0, 255), 3)

        blocked_ev = blocked_intel.evaluate_lane_blockage(
            detections=filtered_dets,
            ego_corridor_polygon=poly_pts,
            frame_width=w,
            frame_height=h,
            road_damages=damages
        )

        cv2.putText(occ_vis, f"Blockage: {blocked_ev.blockage_state} (Clr: {blocked_ev.available_lateral_clearance_px}px)",
                    (30, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.imwrite(str(case_dir / "07_occupancy_ground_contact.jpg"), occ_vis)

        # Stage 7: Full Integrated Dashboard
        risk_res = risk_assessor.assess_frame_risk(
            detections=filtered_dets,
            road_damages=damages,
            blocked_lane_event=blocked_ev
        )
        perf = {"fps": 30.0, "total_ms": 33.3, "det_ms": 18.0}
        final_hud = visualizer.render(
            frame=frame.copy(),
            risk_result=risk_res,
            lane_info=lane_info,
            road_info=road_info,
            road_damages=damages,
            corridor_info=corr_info,
            perf_metrics=perf,
            model_name="yolo26n.pt",
            device_desc="CPU"
        )
        cv2.imwrite(str(case_dir / "08_final_dashboard_telemetry.jpg"), final_hud)

        records.append({
            "test_case": name,
            "dimensions": f"{w}x{h}",
            "raw_detections_count": len(raw_boxes_data),
            "filtered_detections_count": len(filtered_dets),
            "lane_valid": lane_info.get("valid", False),
            "left_lane_pts": len(lane_info.get("left_lane", [])),
            "right_lane_pts": len(lane_info.get("right_lane", [])),
            "corridor_source": corr_info.get("source"),
            "damages_count": len(damages),
            "damages": [
                {
                    "code": d["damage_code"],
                    "bbox": d["bbox"],
                    "is_dl": d.get("is_deep_learning"),
                    "relation": d.get("path_relation")
                }
                for d in damages
            ],
            "blockage_state": blocked_ev.blockage_state,
            "evidence_reason": blocked_ev.evidence_reason,
            "lateral_clearance_px": blocked_ev.available_lateral_clearance_px,
            "risk_status": risk_res["overall_status"]
        })

    with open(output_base / "staged_debug_manifest.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

    print("Staged debug pipeline successfully executed!")
    print(f"Artifacts saved to: {output_base}")


if __name__ == "__main__":
    run_staged_debug()
