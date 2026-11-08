# Multi-Object Tracking & Motion Dynamics

## 1. Tracking Algorithm: ByteTrack Integration

The perception system tracks dynamic obstacles across video frames using Ultralytics ByteTrack:
- **Two-Stage Matching**: Matches high-confidence detections first, followed by low-confidence detections to maintain track continuity through partial occlusions and motion blur.
- **Persistent IDs**: Assigns unique numerical identifiers (`track_id`) maintained throughout the vehicle's field of view.

---

## 2. Track Lifecycle & Motion Classification

In `src/perception/tracker.py`:
- **Track Age**: Counts consecutive frames the object has been observed.
- **Stale Track Purging**: Tracks missing for more than 5 consecutive frames are cleanly purged from memory.
- **Centroid Dynamics**:
  Centroid coordinates $(c_x, c_y)$ are logged across an $N=12$ frame sliding window:
  $$\Delta x = c_x^t - c_x^{t-\Delta t}, \quad \Delta y = c_y^t - c_y^{t-\Delta t}$$
  $$\text{Displacement } d = \sqrt{\Delta x^2 + \Delta y^2}$$

### Classification Rules
- If $d < 5.0\text{ px} \implies$ **Stationary**
- If $|\Delta x| > |\Delta y| \implies$ **Moving Right** ($\Delta x > 0$) or **Moving Left** ($\Delta x < 0$)
- If $|\Delta y| \ge |\Delta x| \implies$ **Moving Down** ($\Delta y > 0$) or **Moving Up** ($\Delta y < 0$)
- Bounding-box scale growth ratio: $\frac{A_{\text{curr}}}{A_{\text{prev}}} > 1.25 \implies$ **Approaching**
