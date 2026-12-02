# Phase 12 — Pareto Front Extraction & Multi-Objective Indicators

## 1. Pareto Extraction & Invariants (`pareto_extractor.py`)

`extract_pareto_front()` executes four verification gates:
1. Filters strictly to `is_feasible == True` solutions validated by Phase 7's independent `validate_schedule()`.
2. Applies `fast_non_dominated_sort` and retains only **Front 1 (`rank = 1`)**.
3. Deduplicates identical objective/chromosome repeats (`deduplicate_by_objectives=True`) without stripping meaningfully distinct trade-offs.
4. Asserts mathematically that **no returned Pareto solution dominates another** (`not dominates(A, B)` for all distinct pairs).

---

## 2. Multi-Objective Performance Indicators (`multi_objective_metrics.py`)

| Indicator | Formula / Meaning | Reference Used (`V1`) | Known Limitations |
| :--- | :--- | :--- | :--- |
| **Pareto Front Size** | Count of unique non-dominated feasible schedules found (`11`–`15`, mean `13.2`). | None required | Sensitive to population capacity (`50`) and objective tie rounding. |
| **Feasibility Rate** | Fraction of population passing all Phase 7 constraints (`100.0%`). | None required | Does not measure optimality convergence alone. |
| **Exact 4D Normalized Hypervolume (`HV`)** | Exact Lebesgue hypervolume (`_hv_recursive`) dominated in `[0, 1]^4` relative to fixed V1 nadir point. Higher = better convergence + spread. | Ideal `[339.42, 0.0, 5673.65, 88.352]`; Nadir `[852.61, 200.0, 7673.8, 119.538]` | Never compare raw HV scores generated with different reference points. |
| **Spacing (`S`)** | Std deviation of nearest-neighbor normalized $L_1$ gaps across the Pareto front (`0` = uniform spread). | Fixed `(Ideal, Nadir)` scaling | Measures uniformity only, not proximity to true front. |
| **GD & IGD** | Euclidean distance from run front to reference (`GD`) and reference to run front (`IGD`). | Combined union Front 1 across 5 seeds (`14` points) | True analytical V1 Pareto front is unknown; empirical union front serves as a proxy benchmark, explaining `GD = IGD = 0.0` for `seed=404` when it covered all 14 union points. |
