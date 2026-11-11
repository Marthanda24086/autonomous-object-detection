"""
Enhanced Sample Media Generator for Autonomous Perception Demo.

Generates realistic road scene frames and varied operational scenarios:
1. test.jpg           : Standard road with lanes, traffic light, pedestrian, and car.
2. pothole_hazard.jpg : Road with deep surface cavity/pothole in driving corridor.
3. curved_road.jpg    : Road with curved polynomial lane boundaries.
4. intersection.jpg   : Road approaching a 4-way / side-road junction with traffic sign.
5. night_scene.jpg    : Low-illumination night driving scene with vehicular lights.
"""

import os
import cv2
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES_DIR = os.path.join(BASE_DIR, "data", "images")
VIDEOS_DIR = os.path.join(BASE_DIR, "data", "videos")

os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(VIDEOS_DIR, exist_ok=True)


def draw_realistic_road_scene(w: int = 1280, h: int = 720, t: float = 0.0) -> np.ndarray:
    """Renders a structured road scene frame with lanes, obstacles, and signals."""
    frame = np.zeros((h, w, 3), dtype=np.uint8)

    # 1. Sky and Ground
    sky_h = int(h * 0.42)
    frame[:sky_h, :] = (210, 190, 160)   # Sky
    frame[sky_h:, :] = (50, 50, 50)      # Asphalt Road

    # Grass / Shoulders
    cv2.fillPoly(frame, [np.array([(0, sky_h), (int(w * 0.15), sky_h), (0, h)], dtype=np.int32)], (35, 110, 35))
    cv2.fillPoly(frame, [np.array([(w, sky_h), (int(w * 0.85), sky_h), (w, h)], dtype=np.int32)], (35, 110, 35))

    # 2. Road Lanes (Perspective converging to horizon)
    # Left Lane Marking (White solid)
    left_top = (int(w * 0.35), sky_h)
    left_bottom = (int(w * 0.18), h)
    cv2.line(frame, left_top, left_bottom, (240, 240, 240), 6, cv2.LINE_AA)

    # Right Lane Marking (White solid)
    right_top = (int(w * 0.65), sky_h)
    right_bottom = (int(w * 0.82), h)
    cv2.line(frame, right_top, right_bottom, (240, 240, 240), 6, cv2.LINE_AA)

    # Center Lane Dashes (Yellow)
    dash_offset = int((t * 120) % 60)
    for y_start in range(sky_h + dash_offset, h, 60):
        frac1 = (y_start - sky_h) / max(1.0, float(h - sky_h))
        frac2 = min(1.0, (y_start + 30 - sky_h) / max(1.0, float(h - sky_h)))
        x_d1 = int(w * 0.50 + (w * 0.50 - w * 0.50) * frac1)
        x_d2 = int(w * 0.50 + (w * 0.50 - w * 0.50) * frac2)
        cv2.line(frame, (x_d1, y_start), (x_d2, min(h, y_start + 30)), (0, 220, 255), 4, cv2.LINE_AA)

    # 3. Traffic Light Signal on Right Side
    tl_x = int(w * 0.88)
    tl_y = int(sky_h * 0.45)
    tl_w = 40
    tl_h = 90
    cv2.rectangle(frame, (tl_x + 16, tl_y + tl_h), (tl_x + 24, h), (100, 100, 100), -1)
    cv2.rectangle(frame, (tl_x, tl_y), (tl_x + tl_w, tl_y + tl_h), (25, 25, 25), -1)
    cv2.rectangle(frame, (tl_x, tl_y), (tl_x + tl_w, tl_y + tl_h), (180, 180, 180), 2)

    is_red = (t < 2.5)
    red_color = (0, 0, 255) if is_red else (0, 0, 80)
    yellow_color = (0, 70, 70)
    green_color = (0, 255, 0) if not is_red else (0, 80, 0)

    cv2.circle(frame, (tl_x + 20, tl_y + 18), 10, red_color, -1)
    cv2.circle(frame, (tl_x + 20, tl_y + 45), 10, yellow_color, -1)
    cv2.circle(frame, (tl_x + 20, tl_y + 72), 10, green_color, -1)

    # 4. Obstacle: Pedestrian crossing in central corridor
    ped_progress = min(1.0, t / 4.0)
    ped_scale = 0.50 + 0.90 * ped_progress
    ped_w = int(50 * ped_scale)
    ped_h = int(130 * ped_scale)
    ped_x = int(w * 0.48 - ped_w / 2.0)
    ped_y = int(sky_h + 40 + (h - sky_h - 180) * ped_progress)

    # Head
    cv2.circle(frame, (ped_x + ped_w // 2, ped_y + int(ped_h * 0.15)), int(ped_w * 0.22), (50, 50, 200), -1)
    # Torso
    cv2.rectangle(frame, (ped_x + int(ped_w * 0.25), ped_y + int(ped_h * 0.30)),
                  (ped_x + int(ped_w * 0.75), ped_y + int(ped_h * 0.70)), (180, 80, 60), -1)
    # Legs
    cv2.line(frame, (ped_x + int(ped_w * 0.35), ped_y + int(ped_h * 0.70)),
             (ped_x + int(ped_w * 0.25), ped_y + ped_h), (20, 20, 20), 4)
    cv2.line(frame, (ped_x + int(ped_w * 0.65), ped_y + int(ped_h * 0.70)),
             (ped_x + int(ped_w * 0.75), ped_y + ped_h), (20, 20, 20), 4)

    # 5. Vehicle in Right Lane
    car_x = int(w * 0.70)
    car_y = int(sky_h + 100)
    cv2.rectangle(frame, (car_x, car_y), (car_x + 130, car_y + 70), (0, 130, 240), -1)
    cv2.circle(frame, (car_x + 25, car_y + 70), 12, (20, 20, 20), -1)
    cv2.circle(frame, (car_x + 105, car_y + 70), 12, (20, 20, 20), -1)

    return frame


def draw_pothole_scene(w: int = 1280, h: int = 720) -> np.ndarray:
    """Renders a scene highlighting a severe road pothole / cavity in the driving corridor."""
    frame = draw_realistic_road_scene(w, h, t=0.5)

    # Draw dark irregular cavity with jagged edges
    pot_cx = int(w * 0.46)
    pot_cy = int(h * 0.72)
    pot_rx = 55
    pot_ry = 32

    # Outer asphalt degradation / fracture ring
    cv2.ellipse(frame, (pot_cx, pot_cy), (pot_rx + 8, pot_ry + 6), 12, 0, 360, (25, 25, 25), 3)
    # Deep cavity core
    cv2.ellipse(frame, (pot_cx, pot_cy), (pot_rx, pot_ry), 12, 0, 360, (15, 15, 15), -1)
    # Inner shadow depth
    cv2.ellipse(frame, (pot_cx - 4, pot_cy - 3), (pot_rx - 12, pot_ry - 8), 12, 0, 360, (5, 5, 5), -1)

    return frame


def draw_curved_road_scene(w: int = 1280, h: int = 720) -> np.ndarray:
    """Renders a sharp curved highway segment demonstrating polynomial lane fitting."""
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    sky_h = int(h * 0.40)
    frame[:sky_h, :] = (215, 195, 170)
    frame[sky_h:, :] = (55, 55, 55)

    # Grass
    cv2.fillPoly(frame, [np.array([(0, sky_h), (int(w * 0.20), sky_h), (0, h)], dtype=np.int32)], (40, 115, 40))
    cv2.fillPoly(frame, [np.array([(w, sky_h), (int(w * 0.80), sky_h), (w, h)], dtype=np.int32)], (40, 115, 40))

    # Curve points (2nd-order curve bending right)
    y_vals = np.linspace(sky_h, h, 60)
    left_pts = []
    right_pts = []
    for y in y_vals:
        norm_y = (y - sky_h) / float(h - sky_h)
        # Curve equation: x = x0 + curve * (y - y0)^2
        curve_shift = int(140 * (norm_y ** 1.8))
        lx = int(w * 0.32 + (w * 0.15 - w * 0.32) * (1 - norm_y) + curve_shift)
        rx = int(w * 0.68 + (w * 0.85 - w * 0.68) * (1 - norm_y) + curve_shift)
        left_pts.append((lx, int(y)))
        right_pts.append((rx, int(y)))

    for i in range(len(left_pts) - 1):
        cv2.line(frame, left_pts[i], left_pts[i + 1], (240, 240, 240), 6, cv2.LINE_AA)
        cv2.line(frame, right_pts[i], right_pts[i + 1], (240, 240, 240), 6, cv2.LINE_AA)

    return frame


def draw_intersection_scene(w: int = 1280, h: int = 720) -> np.ndarray:
    """Renders an urban intersection scene with a stop sign and side road entry."""
    frame = draw_realistic_road_scene(w, h, t=1.0)
    sky_h = int(h * 0.42)

    # Lateral cross street intersecting on left
    cv2.fillPoly(frame, [np.array([(0, int(h * 0.50)), (int(w * 0.28), int(h * 0.50)),
                                   (int(w * 0.25), int(h * 0.62)), (0, int(h * 0.62))], dtype=np.int32)], (50, 50, 50))

    # Stop Sign on right shoulder
    ss_x = int(w * 0.82)
    ss_y = int(sky_h * 0.80)
    # Post
    cv2.line(frame, (ss_x, ss_y + 35), (ss_x, ss_y + 160), (120, 120, 120), 4)
    # Octagon
    pts = np.array([
        (ss_x - 12, ss_y), (ss_x + 12, ss_y),
        (ss_x + 28, ss_y + 16), (ss_x + 28, ss_y + 40),
        (ss_x + 12, ss_y + 56), (ss_x - 12, ss_y + 56),
        (ss_x - 28, ss_y + 40), (ss_x - 28, ss_y + 16)
    ], dtype=np.int32)
    cv2.fillPoly(frame, [pts], (20, 20, 220))
    cv2.polylines(frame, [pts], True, (240, 240, 240), 2)
    cv2.putText(frame, "STOP", (ss_x - 22, ss_y + 34), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 2)

    return frame


def draw_night_scene(w: int = 1280, h: int = 720) -> np.ndarray:
    """Renders low-light nighttime road scene with headlight illumination cones."""
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    sky_h = int(h * 0.42)

    # Very dark night sky and road
    frame[:sky_h, :] = (15, 12, 10)
    frame[sky_h:, :] = (20, 20, 20)

    # Headlight illumination cone on asphalt
    overlay = frame.copy()
    cone_pts = np.array([
        (int(w * 0.25), h), (int(w * 0.40), sky_h + 30),
        (int(w * 0.60), sky_h + 30), (int(w * 0.75), h)
    ], dtype=np.int32)
    cv2.fillPoly(overlay, [cone_pts], (90, 90, 85))
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

    # Faint lane markings in light cone
    cv2.line(frame, (int(w * 0.36), sky_h + 40), (int(w * 0.24), h), (180, 180, 180), 5, cv2.LINE_AA)
    cv2.line(frame, (int(w * 0.64), sky_h + 40), (int(w * 0.76), h), (180, 180, 180), 5, cv2.LINE_AA)

    # Lead vehicle red taillights
    lead_x = int(w * 0.50)
    lead_y = int(sky_h + 70)
    cv2.rectangle(frame, (lead_x - 45, lead_y), (lead_x + 45, lead_y + 40), (30, 30, 35), -1)
    # Glowing red taillights
    cv2.circle(frame, (lead_x - 35, lead_y + 25), 8, (0, 0, 255), -1)
    cv2.circle(frame, (lead_x + 35, lead_y + 25), 8, (0, 0, 255), -1)

    return frame


def create_sample_files():
    """Generates all sample test images and video."""
    print("Generating comprehensive test dataset in data/images/ ...")

    # 1. Standard test scene
    img_std = draw_realistic_road_scene(1280, 720, t=2.0)
    cv2.imwrite(os.path.join(IMAGES_DIR, "test.jpg"), img_std)
    print("  -> Saved: data/images/test.jpg")

    # 2. Pothole scene
    img_pot = draw_pothole_scene(1280, 720)
    cv2.imwrite(os.path.join(IMAGES_DIR, "pothole_hazard.jpg"), img_pot)
    print("  -> Saved: data/images/pothole_hazard.jpg")

    # 3. Curved road
    img_curv = draw_curved_road_scene(1280, 720)
    cv2.imwrite(os.path.join(IMAGES_DIR, "curved_road.jpg"), img_curv)
    print("  -> Saved: data/images/curved_road.jpg")

    # 4. Intersection scene
    img_inter = draw_intersection_scene(1280, 720)
    cv2.imwrite(os.path.join(IMAGES_DIR, "intersection.jpg"), img_inter)
    print("  -> Saved: data/images/intersection.jpg")

    # 5. Night scene
    img_night = draw_night_scene(1280, 720)
    cv2.imwrite(os.path.join(IMAGES_DIR, "night_scene.jpg"), img_night)
    print("  -> Saved: data/images/night_scene.jpg")

    # 6. Sample video (5 seconds @ 30 FPS)
    video_path = os.path.join(VIDEOS_DIR, "sample.mp4")
    print(f"Generating sample test video ({video_path} - 5s @ 30 FPS)...")
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(video_path, fourcc, 30.0, (1280, 720))
    total_frames = 150
    for i in range(total_frames):
        t = (i / float(total_frames)) * 5.0
        f = draw_realistic_road_scene(1280, 720, t=t)
        writer.write(f)
    writer.release()
    print(f"  -> Saved: {video_path}")
    print("Sample generation complete!")


if __name__ == "__main__":
    create_sample_files()
