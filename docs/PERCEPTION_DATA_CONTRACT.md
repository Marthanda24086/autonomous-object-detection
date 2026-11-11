# ForensiRoad: Central Perception Data Contract & Architecture Specifications

## 1. Overview
The Central Perception Data Contract provides a standardized, strongly-typed schema for all sensor inferences, geometric features, hazard detections, and scene-understanding events across the ForensiRoad autonomous perception framework.

---

## 2. Coordinate System and Boundary Conventions

1. **Original Frame Normalization:**
   - All spatial outputs (`bbox_xyxy`, `points_xy`, `polygon_xy`, `ground_contact_pt`) are expressed in **absolute integer/floating-point pixel coordinates of the original input video frame** $(W \times H)$.
   - Intermediate model tensors ($640 \times 640$, letterbox padded, or sliced crops) MUST be inverted and mapped back to native frame coordinates before instantiating contract entities.
2. **Bounding Box Invariant:**
   - Format: `(x1, y1, x2, y2)` where:
     $$0 \le x_1 < x_2 \le W - 1, \quad 0 \le y_1 < y_2 \le H - 1$$
   - Enforced by `clip_and_validate_bbox(bbox, frame_w, frame_h)`.
3. **Ground-Contact Point:**
   - In 2D perspective vision, obstacle lane occupancy cannot be evaluated from the bounding box center $(x_c, y_c)$ because tall vehicles or pedestrians project their center high into adjacent or background lanes.
   - The contract defines the **ground-contact point** as:
     $$\mathbf{p}_{\text{ground}} = \left( \frac{x_1 + x_2}{2}, \; y_2 \right)$$
   - Only this footprint is tested against lane polygons.

---

## 3. Data Contract Entities

### 3.1 `Detection`
Represents an individual physical object detected on the road or roadside:
- `detection_id`: Unique string identifier (`"det_001"`).
- `class_id` & `class_name`: Source taxonomy identifiers (e.g. `2`, `"car"`).
- `canonical_name` & `super_category`: Resolved ontology mapping (e.g. `"car"`, `"road_user"`).
- `bbox_xyxy`: `(x1, y1, x2, y2)` pixel box.
- `ground_contact_pt`: `(x_ground, y_ground)` baseline footprint.
- `confidence`: Calibrated prediction score ($[0.0, 1.0]$).
- `class_uncertainty` & `localization_uncertainty`: Explicit variance metrics.
- `track_id`: Persistent temporal tracking identifier.
- `velocity_px`: Estimated 2D image velocity $(v_x, v_y)$ in px/frame.
- `motion_state`: `"approaching"`, `"receding"`, `"stationary"`, or `"lateral"`.
- `lane_assignment`: `"EGO_LANE"`, `"LEFT_ADJACENT"`, `"RIGHT_ADJACENT"`, or `"ROADSIDE"`.

### 3.2 `RoadSurfaceGeometry`
Separates road geometry into distinct, non-interchangeable spatial entities:
1. **`paved_road_polygon`**: Total continuous paved asphalt surface.
2. **`drivable_area_polygon`**: Portions of asphalt that are legally and physically unobstructed.
3. **`ego_lane_polygon`**: The current travel corridor bounded by the ego vehicle's immediate left and right lane markings.
4. **`left_adjacent_polygon`** & **`right_adjacent_polygon`**: Flanking lanes for passing or evasive maneuvers.
5. **`left_shoulder_polygon`** & **`right_shoulder_polygon`**: Paved or gravel safety margins outside active travel lanes.
6. **`roadside_polygon`**: Non-drivable verges, curbs, sidewalks, and embankments.

### 3.3 `RoadDamageHazard`
Represents localized pavement deterioration:
- `damage_code`: Standardized RDD2022 code (`"D00"`, `"D10"`, `"D20"`, `"D40"`) or `"DEBRIS"`.
- `severity`: `"MILD"`, `"MODERATE"`, `"SEVERE"` based on spatial extent and depth gradients.
- `in_ego_path`: Boolean indicating direct trajectory collision risk.

### 3.4 `BlockedLaneEvent`
Represents semantic blockage reasoning:
- `lane_id`: Targeted lane (`"EGO_LANE"`).
- `blockage_state`: `"CLEAR"`, `"PARTIALLY_OBSTRUCTED"`, `"FULLY_OBSTRUCTED"`, `"CLOSED"`, `"UNKNOWN"`.
- `blocking_object_ids`: List of contributing obstacle track IDs.
- `available_lateral_clearance_px`: Measured clearance remaining for traversal.
- `alternative_lane_candidates`: Evaluated evasive paths (e.g. `["LEFT_LANE_CLEAR_CANDIDATE"]`).

### 3.5 `FramePerceptionResult`
Master container aggregating frame timestamp, quality, detections, lanes, damage, structures, blockages, and the explainable risk state (`SAFE`, `CAUTION`, `STOP`, `UNKNOWN`, `LOW_VISIBILITY`, `PERCEPTION_DEGRADED`).
