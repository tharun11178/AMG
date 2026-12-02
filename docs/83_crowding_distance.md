# Phase 12 — Crowding Distance & Diversity Preservation

## 1. Purpose

Non-dominated sorting alone cannot differentiate two individuals sitting in the same Pareto front (`rank = 1`), nor prevent solutions from clumping in one narrow corner of `(Makespan, Cost, Energy)`. **Crowding distance** ([crowding_distance.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/nsga2/crowding_distance.py)) estimates the normalized perimeter of the cuboid surrounding each schedule in objective space.

---

## 2. Algorithm, Normalization & Edge-Case Guards

For a front $F$ of size $k$:
1. **Small Fronts ($k \le 2$):** Assign $\infty$ (`float("inf")`) to all members.
2. **Initialize:** Set $d_i = 0.0$ for all $i \in F$.
3. **Loop over each objective $m \in \{0, 1, 2, 3\}$:**
   - Sort $F$ ascending by $f_m$.
   - Set boundary extremes $d_{\text{first}} = \infty$ and $d_{\text{last}} = \infty$ so extreme minimum/maximum endpoints along every axis are preserved.
   - Compute range $\Delta_m = \max(f_m) - \min(f_m)$.
   - **Zero-Range Guard:** If $\Delta_m \le 10^{-12}$ (for example, every Pareto schedule on V1 achieves `total_tardiness = 0.0`), skip normalization for axis $m$ cleanly—preventing `ZeroDivisionError`.
   - Otherwise, for interior indices $j = 1 \dots k-2$ (unless already $\infty$), add:
     $$d_j \leftarrow d_j + \frac{f_m(j+1) - f_m(j-1)}{\Delta_m}$$

Higher crowding distance indicates a more isolated, diversity-enhancing trade-off schedule and wins tie-breaks during both environmental survival selection and crowded tournament parent selection.
