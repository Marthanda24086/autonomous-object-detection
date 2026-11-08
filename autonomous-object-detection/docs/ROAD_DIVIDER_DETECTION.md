# Road Divider, Central Median, and Guardrail Detection

## 1. Overview
The **Road Divider Detection** module (`src/perception/road_divider_detection.py`) detects and classifies physical road dividers, concrete barriers (Jersey barriers), central medians, and metal guardrails.

---

## 2. Categorization & Classes

| Category | Identifier | Primary Source Class | Spatial Role |
| :--- | :--- | :--- | :--- |
| **Central Median** | `CENTRAL_MEDIAN` | Cityscapes Class 3 (`wall`) / Class 4 (`fence`) | Separates opposing oncoming traffic directions; located centrally ($0.38W \le X \le 0.62W$). |
| **Concrete Divider** | `CONCRETE_DIVIDER` | Cityscapes Class 3 (`wall`) | Solid concrete structure / Jersey barrier on highway shoulders or work zones. |
| **Metal Guardrail** | `METAL_GUARDRAIL` | Cityscapes Class 4 (`fence`) | Roadside steel W-beam safety crash barrier. |
| **Raised Curb** | `RAISED_CURB` | Cityscapes Class 1 (`sidewalk`) / Sobel Edges | Low concrete elevation separating roadway from pedestrian sidewalk. |

---

## 3. Geometric Reasoning

A common error in naive perception systems is mislabeling every building wall or perimeter fence as a road divider. This module applies strict spatial and geometric filters:
1. **Vertical Range:** Filter out structures located above the road horizon ($Y < 0.40H$).
2. **Aspect Ratio:** Guardrails and medians exhibit high horizontal or longitudinal elongation along the driving axis.
3. **Lateral Position:** Evaluated relative to the vehicle's driving corridor:
   - Central structures with $X \approx W/2$ are classified as `CENTRAL_MEDIAN` with `separates_traffic = True`.
   - Structures on the left ($X < 0.38W$) or right ($X > 0.62W$) are classified as lateral safety barriers or guardrails.

---

## 4. Corridor Clearance Integration

When a central median or road divider encroaches upon the navigation corridor, the system triggers:
1. **Dynamic Corridor Clamping:** The navigation corridor bounds are shifted inward to guarantee a safe buffer distance from the barrier.
2. **Caution Warning in Risk Assessor:** `Road divider/median boundary encroaches driving corridor`.
