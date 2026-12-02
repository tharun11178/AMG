# 41 — Processing-Time Estimation Method (Non-ML)

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 7 — Basic Flexible Job Shop Scheduling Engine  
> **Document Purpose:** Document how [`processing_time_estimator.py`](../src/scheduling/processing_time_estimator.py) estimates operation durations without ML models and transparently distinguishes observed vs. fallback estimates.

---

## 1. Lookup & Fallback Hierarchy

Because ML prediction models are deferred to Phases 9–10, Phase 7 uses a transparent three-tier estimator backed by validated `data/processed/v1/observations.csv`:

1. **Tier 1 (`observed_exact_pair`, `fallback_used = False`):**  
   Computes the **median** of historical `processing_time` values matching the exact `(operation_id, machine_id)` pair. Using the median reduces sensitivity to extreme statistical tail observations.
2. **Tier 2 (`observed_attribute_match`, `fallback_used = False`):**  
   If no exact `(operation_id, machine_id)` row exists, looks up the median across historical observations sharing the same `(process_id, machine_id, material_id, quantity)`.
3. **Tier 3 (`deterministic_fallback`, `fallback_used = True`):**  
   If no matching observation exists at all, computes a deterministic engineering estimate:
   $$\text{duration} = \max\left(1.0,\; \text{setup\_time} + \frac{\text{quantity} \cdot u_{\text{process}} \cdot (\text{hardness}/100)^{0.42} \cdot (0.65 + 0.16 \cdot \text{complexity}^{1.18})}{\text{speed\_factor}}\right)$$
   and flags `fallback_used = True`.

---

## 2. Observed V1 Coverage

- In V1 (`40` compatible `(operation_id, machine_id)` pairs), **`39`** pairs have direct observations in `observations.csv`, while **`('O004-04', 'M01')`** has `0` historical samples and exercises Tier 3 (`deterministic_fallback`).
- Whenever `SPT`, `EDD`, or `PRIORITY` assigns `O004-04` to `M01` (whereas `FCFS` places `O004-04` on `M04`, which *is* observed), `fallback_count = 1` is explicitly recorded in `schedule_metrics.csv` and `schedule_validation_report.csv`.

---

## 3. Distinction Between Terms

- **Observed Processing Time:** Actual historical duration recorded in `observations.csv` after execution.
- **Estimated Processing Time (Tier 1 / Tier 2):** Median summary of historical observations used at planning time before execution.
- **Fallback Processing Time (Tier 3):** Deterministic formula used when no historical observations match `(operation, machine)`.
