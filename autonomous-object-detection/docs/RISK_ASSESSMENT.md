# Explainable Collision Risk Assessment & Hysteresis

## 1. Safety State Definitions

The risk assessment engine translates continuous vision detections into actionable vehicle safety decisions:

- **SAFE (Green)**: Nominal driving conditions. No high-priority obstacles detected in the projected travel path.
- **CAUTION (Yellow / Amber)**: Potential hazard detected. Obstacles approaching the driving corridor or adjacent-lane traffic requiring driver alertness.
- **STOP (Red)**: Critical emergency state. Immediate obstacle obstructing the ego-vehicle's driving corridor or an active RED traffic light.

---

## 2. Explainable Rule Matrix

| Obstacle Category | Proximity | In Corridor? | Motion / Depth Trend | Assigned Risk | Rationale Output |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Pedestrian / Cyclist** | NEAR / MEDIUM | **YES** | Any | **STOP** | Vulnerable Road User directly in driving corridor |
| **Vehicle / Obstacle** | NEAR | **YES** | Any | **STOP** | Obstacle obstructing corridor at critical NEAR proximity |
| **Vehicle / Obstacle** | MEDIUM | **YES** | Approaching | **STOP** | Obstacle in corridor rapidly approaching ego-vehicle |
| **Vehicle / Obstacle** | MEDIUM | **YES** | Stationary/Receding | **CAUTION** | Obstacle located ahead in driving corridor at MEDIUM range |
| **Any Road Obstacle** | NEAR / MEDIUM | NO (Side Lane) | Approaching Corridor | **CAUTION** | Side obstacle moving toward driving corridor |
| **Vehicle** | NEAR | NO (Side Lane) | Stationary | **CAUTION** | Vehicle in adjacent lane at close proximity |
| **Any Obstacle** | FAR | Any | Any | **SAFE** | Obstacle outside primary collision danger zone |
| **Traffic Light** | Any | Roadside | State = RED | **STOP** | RED Traffic Light active: Immediate stop required |
| **Traffic Light** | Any | Roadside | State = YELLOW | **CAUTION** | YELLOW Traffic Light: Prepare to stop |

---

## 3. Safety Hysteresis Algorithm

To eliminate rapid oscillation between states (e.g., flickering between STOP and SAFE caused by sensor noise):
1. **Immediate Escalation**: Any trigger for `STOP` or `CAUTION` escalates the system state instantly in the current frame ($0$ frame delay).
2. **Delayed De-escalation**: De-escalating from `STOP` to `SAFE` requires $N=3$ consecutive clear frames where no hazardous obstacles are detected.
