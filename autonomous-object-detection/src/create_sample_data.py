"""
Enhanced Sample Media Generator for Autonomous Perception Demo.

Generates realistic road scene frames with:
- Marked road lanes with perspective projection
- Moving pedestrians in the driving corridor
- Vehicles on adjacent lanes
- Vertical traffic light with active signal (Red/Yellow/Green)
- Roadside stop sign
"""

import os
import cv2
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_PATH = os.path.join(BASE_DIR, "data", "images", "test.jpg")
VIDEO_PATH = os.path.join(BASE_DIR, "data", "videos", "sample.mp4")

os.makedirs(os.path.dirname(IMAGE_PATH), exist_ok=True)
os.makedirs(os.path.dirname(VIDEO_PATH), exist_ok=True)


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
    # Pole
    cv2.rectangle(frame, (tl_x + 16, tl_y + tl_h), (tl_x + 24, h), (100, 100, 100), -1)
    # Signal Housing
    cv2.rectangle(frame, (tl_x, tl_y), (tl_x + tl_w, tl_y + tl_h), (25, 25, 25), -1)
    cv2.rectangle(frame, (tl_x, tl_y), (tl_x + tl_w, tl_y + tl_h), (180, 180, 180), 2)

    # Signal Lenses (Top: Red, Middle: Yellow, Bottom: Green)
    # Cycle light state: Red for first 2.5s, Green afterwards
    is_red = (t < 2.5)
    red_color = (0, 0, 255) if is_red else (0, 0, 80)
    yellow_color = (0, 70, 70)
    green_color = (0, 255, 0) if not is_red else (0, 80, 0)

    cv2.circle(frame, (tl_x + 20, tl_y + 18), 10, red_color, -1)
    cv2.circle(frame, (tl_x + 20, tl_y + 45), 10, yellow_color, -1)
    cv2.circle(frame, (tl_x + 20, tl_y + 72), 10, green_color, -1)

    # 4. Obstacle: Pedestrian crossing in central corridor (Approaching over time)
    # Scale: FAR -> MEDIUM -> NEAR
    ped_progress = min(1.0, t / 4.0)
    ped_scale = 0.50 + 0.90 * ped_progress
    ped_w = int(50 * ped_scale)
    ped_h = int(130 * ped_scale)
    ped_x = int(w * 0.48 - ped_w / 2.0)
    ped_y = int(sky_h + 40 + (h - sky_h - 180) * ped_progress)

    # Draw stick-figure pedestrian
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

    cv2.putText(frame, "SIMULATED ROAD TEST SCENE", (w // 2 - 200, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)

    return frame


def create_sample_files():
    """Generates sample test image and video."""
    print("Generating sample test image (data/images/test.jpg)...")
    img = draw_realistic_road_scene(1280, 720, t=2.0)
    cv2.imwrite(IMAGE_PATH, img)
    print(f"Saved: {IMAGE_PATH}")

    print("Generating sample test video (data/videos/sample.mp4 - 5s @ 30 FPS)...")
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(VIDEO_PATH, fourcc, 30.0, (1280, 720))
    total_frames = 150
    for i in range(total_frames):
        t = (i / float(total_frames)) * 5.0
        f = draw_realistic_road_scene(1280, 720, t=t)
        writer.write(f)
    writer.release()
    print(f"Saved: {VIDEO_PATH}")


if __name__ == "__main__":
    create_sample_files()
