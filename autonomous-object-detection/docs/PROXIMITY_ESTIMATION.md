# Relative Proximity Estimation

## 1. Geometric Screen Occupancy Formulation

In monocular vision systems without dedicated range sensors, relative spatial proximity is derived from 2D bounding box geometry relative to the camera viewport:

$$\text{Area Ratio } (A_{\text{ratio}}) = \frac{\text{Width}_{\text{bbox}} \times \text{Height}_{\text{bbox}}}{\text{Width}_{\text{frame}} \times \text{Height}_{\text{frame}}}$$

---

## 2. Thresholds & Proximity Levels

The area ratio is mapped into discrete proximity categories:

$$\text{Proximity Level} = \begin{cases}
\text{FAR} & \text{if } A_{\text{ratio}} \le 0.04 \quad (\le 4\% \text{ of screen}) \\
\text{MEDIUM} & \text{if } 0.04 < A_{\text{ratio}} \le 0.15 \quad (4\% - 15\%) \\
\text{NEAR} & \text{if } A_{\text{ratio}} > 0.15 \quad (> 15\%)
\end{cases}$$

### Depth Map Refinement
When `yolo26n-depth.pt` is active, the relative depth statistic directly refines the proximity level:
- If extracted median depth $D < 1.2 \implies$ Promoted directly to **NEAR**.
- If $D < 3.0$ and geometric category is FAR $\implies$ Promoted to **MEDIUM**.

### Temporal Majority Voting
To avoid abrupt flickering at threshold boundaries, proximity decisions are smoothed over a rolling $N=5$ frame buffer using safety-biased majority voting.
