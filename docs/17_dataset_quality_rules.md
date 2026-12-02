# 17 — Synthetic Data Quality & Validation Rules

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 3 — Factory Dataset Design  
> **Document Purpose:** Define synthetic data generation principles (Task 20) to avoid trivial deterministic formulas, and establish the complete General, Manufacturing, and ML Data Quality Checklist (Task 21) plus failure-handling policy.

---

## 1. Synthetic Data Quality Requirements (Task 20)

Because AMG-DM uses **synthetic manufacturing data** rather than real factory logs, poorly designed generation formulas can invalidate ML experiments.

### 1.1 Avoiding the "Deterministic Formula Trap"
If the Phase 4 generator computes:
$$\text{Processing Time} = \text{Quantity} \times \text{Complexity} \times \text{Machine Speed}$$
then even a trivial linear regression or tiny decision tree will score $R^2 \approx 1.0$, creating a **false illusion of ML intelligence**.

### 1.2 Required Realism Mechanisms for Phase 4 Design
To create meaningful, non-trivial learning challenges while staying transparent:

1. **Multi-Factor Non-Linear Interactions:**
   - Base machining time should depend non-linearly on `quantity` (fixed setup + per-unit cycle time with batch learning/warm-up), `complexity`, `material_hardness`, `machine_speed_factor`, and `process_id` base rates.
   - Tool degradation (`tool_condition`) should slow down cutting non-linearly once wear drops below a threshold (e.g., `< 0.5`) and interact with `material_hardness` to elevate `energy_kwh` and defect probability.
   - High `machine_workload` (`> 0.75`) should introduce congestion/thermal slowdown and variance.
2. **Controlled Variability & Heteroscedastic Noise:**
   - Add bounded random noise (e.g., log-normal or truncated Gaussian variation) whose variance scales with operation complexity and poor tool condition—realistic shop-floor jitter rather than uniform +/- 0% determinism.
3. **Operating Regimes & Scenario Variability:**
   - Generate distinct **operating regimes** across scenarios (`normal_load`, `high_congestion`, `worn_tool_regime`, `hard_material_batch`) so models must generalize across regimes rather than memorizing one operating point.
4. **Independent Evaluation Regimes (Stress Testing):**
   - Reserve held-out test scenarios (`SCxxx`) with unseen combinations of order sizes, material mixes, and disruption intensity to test whether ML models actually learned transferable patterns.
5. **Data Provenance & Synthetic Limitations:**
   - Tag every generated file with `data_provenance = "synthetic"`, `generator_version`, `random_seed`, and `configuration_hash`.
   - Explicitly acknowledge in research reporting that ML accuracy on synthetic data measures *fidelity to simulated factory dynamics*, **not** validated performance on a physical industrial plant.

---

## 2. Comprehensive Data Quality Rules (Task 21)

Every dataset entering SQLite or ML pipelines must pass all three validation tiers below.

### 2.1 General Integrity Checks
- [ ] **Unique Primary Keys:** No duplicate IDs in `machine_id`, `product_id`, `process_id`, `material_id`, `tool_id`, `order_id`, `operation_id`, `observation_id`, `event_id`, `schedule_id`, `simulation_id`, `experiment_id`, or composite keys.
- [ ] **Valid Foreign Keys:** Every `product_id`, `material_id`, `process_id`, `tool_id`, `order_id`, `operation_id`, `machine_id`, `schedule_id`, and `simulation_id` references an existing parent record.
- [ ] **No Missing Required Values:** Zero `NULL`/`NaN`/empty strings in required columns.
- [ ] **Correct Data Types:** Integers, floats, booleans, and strings strictly match `data/schemas/*.json`.
- [ ] **Valid Categorical Enums:** `status`, `event_type`, `severity`, `schedule_stage`, `data_provenance`, and `quality_label` only contain documented allowed values.
- [ ] **Canonical ID Patterns:** IDs match regex conventions (no `P01` vs. `P001` ambiguity).

### 2.2 Manufacturing & Scheduling Domain Checks
- [ ] **Nonnegative Durations & Metrics:** `processing_time >= 0`, `setup_time >= 0`, `duration >= 0`, `cost >= 0`, `total_cost >= 0`, `energy_kwh >= 0`, `total_energy >= 0`, `power_kw >= 0`, `hourly_cost >= 0`.
- [ ] **Positive Quantities & Multipliers:** `quantity > 0`, `batch_size > 0`, `batch_size <= orders.quantity`, `speed_factor > 0`, `hardness > 0`.
- [ ] **Valid Time Windows:** `release_time >= 0`, `due_time >= release_time`, `start_time >= 0`, and `end_time >= start_time`.
- [ ] **Bounded Scales:** `1 <= complexity <= 5`, `1 <= priority <= 5`, `0.0 <= tool_condition <= 1.0`, `0.0 <= compatibility_score <= 1.0`, `0.0 <= machine_workload <= 1.0`, `0.0 <= machine_utilization <= 100.0`.
- [ ] **Valid Machine Compatibility:** Every row in `schedule_operations.csv` assigns `operation_id` to a `machine_id` marked `compatible = true` in `operation_machine_compatibility.csv`.
- [ ] **Valid Operation Precedence (DAG Check):** All IDs in `operation_precedence.csv` exist in `operations.csv`, there are no self-loops (`pred != succ`), and the precedence graph contains **zero cycles**.
- [ ] **Valid Routing Completeness:** Every order in `orders.csv` has between `4` and `8` operations (V1 baseline) with contiguous or valid sequence order and connected precedence.
- [ ] **Disruption & Capacity Feasibility:** Scheduled intervals on any machine never overlap (`Capacity = 1`) and never overlap active `BREAKDOWN`/`MAINTENANCE` intervals for that machine.

### 2.3 Machine Learning Dataset Checks (`observations.csv`)
- [ ] **No Missing Targets:** `processing_time`, `cost`, `energy_kwh`, and `quality_label` have zero `NaN`s.
- [ ] **Feature Range Validation:** All numeric inputs fall within documented physical/simulated bounds.
- [ ] **Decision-Time Leakage Audit:** Automated column check ensures target variables (`processing_time`, `cost`, `energy_kwh`, `quality_label`) and identifiers (`observation_id`, `operation_id`, `scenario_id`) are **excluded** from `X_train` / `X_test`.
- [ ] **Scenario/Group Isolation:** Verify zero overlap of `scenario_id` (and `order_id` / `simulation_id`) between `train`, `validation`, and `test` sets.
- [ ] **Target Distribution Inspection:** Log histograms, mean/std/quantiles of regression targets and class balance ratio of `quality_label` before training.
- [ ] **Outlier Policy:** Extreme values (e.g., > 99.5th percentile) must be **investigated** (check whether caused by legitimate worn-tool + hard-material regimes or generator bugs)—never blindly deleted.

---

## 3. How Validation Failures Must Be Handled

Following **Principle 13 (No Silent Failure)**:
1. **Hard Errors (Reject & Halt):** Missing required columns, duplicate PKs, broken FKs, precedence cycles, negative time/cost/energy, incompatible machine assignments, or train/test scenario overlap **must halt** ingestion/training and output a structured JSON/Markdown **Validation Report** listing exact failing rule, table, row ID, and value.
2. **Soft Warnings (Log & Inspect):** Statistical anomalies (e.g., heavy class imbalance `< 3%` defects, or high-percentile outliers that remain physically plausible) log a visible warning in the report for manual review without corrupting valid runs.
