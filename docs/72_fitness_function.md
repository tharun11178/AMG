# Phase 11 — Fitness Function & Feasibility-First Objective

## 1. Optimization Objective: Minimize Makespan

Makespan measures total factory completion horizon across all operations:
$$\text{Makespan} = C_{\max} = \max_{i \in \mathcal{O}} C_i$$
where $C_i$ is the scheduled completion time (`end_time`) of operation $i$.

Although [fitness.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/genetic_algorithm/fitness.py) also supports alternative single-objective configurations (`total_tardiness`, `total_cost`, `total_energy`) via `GAConfig.objective`, Phase 11 optimizes **only Makespan** (multi-objective trade-offs belong to Phase 12 NSGA-II).

---

## 2. Feasibility-First Fitness Mapping

Because Evolutionary Selection maximizes scalar `fitness`, feasible and infeasible solutions are separated strictly:
1. **Feasible Schedule** (`validate_schedule().is_feasible == True`):
   $$\text{fitness} = \frac{1.0}{1.0 + \max(0.0, \text{objective\_value})} \in (0, 1]$$
   Lower Makespan produces strictly higher `fitness` smoothly without arbitrary scaling constants (e.g., `484.88 min` -> `0.00205812`; `406.63 min` -> `0.00245321`).
2. **Infeasible Schedule** (`is_feasible == False`):
   $$\text{fitness} = -1000.0 - \text{len}(\text{errors}) - \text{objective\_value} < 0$$
   Guarantees no infeasible shortcut can ever outrank any valid manufacturing schedule.

---

## 3. Processing-Time Estimation Provenance (`schedule_evaluator.py`)

Follows the required hierarchy deterministically before each experiment:
1. **`ml_selected` (Primary)**: Loads Phase 10 selected `linear_regression` predictor via `PredictionService.from_selected()` and builds exact 24-feature decision-time inputs (using V1 shift `'SHIFT_1'`).
2. **`phase7_estimator` (Secondary / Automatic Fallback)**: Uses Phase 7's `ProcessingTimeEstimator` historical medians.
3. **`fallback`**: Pure engineering formula without historical lookups.

All duration estimates are precomputed identically for **both** Phase 7 baseline rules and every GA evaluation, preserving fairness and determinism.
