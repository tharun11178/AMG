# 16 — Machine Learning Feature & Target Design

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 3 — Factory Dataset Design  
> **Document Purpose:** Design the leak-free ML feature matrices, targets, problem formulations, and evaluation metrics for all four predictive models (Processing Time, Cost, Energy, and Quality Risk).

---

## 1. The Golden Rule: Decision-Time vs. Post-Execution Data

Before scheduling an operation on a machine, AMG-DM only knows **pre-execution (decision-time) facts**. It does **not** know how long the operation *actually* took, how much electricity it *actually* drew, or whether a defect *actually* occurred until **after** manufacturing finishes.

| Feature Category | Available Before Operation Begins? | Allowed as Model Input? | Examples |
|---|---|---|---|
| **Identifiers & Provenance** (`observation_id`, `operation_id`, `scenario_id`) | Yes (metadata) | **NO** (causes memorization / overfitting) | `OBS00001`, `SC001` |
| **Static Engineering & Order Attributes** | **Yes** | **YES** | `process_id`, `product_id`, `material_id`, `quantity`, `complexity`, `material_hardness`, `setup_time`, `batch_size` |
| **Candidate Machine & Tool State** | **Yes** | **YES** | `machine_type`, `machine_speed_factor`, `machine_hourly_cost`, `machine_power_kw`, `tool_condition`, `machine_workload`, `shift` |
| **Actual Observed Outcomes** (`processing_time`, `cost`, `energy_kwh`, `quality_label`) | **NO (Observed ONLY AFTER execution)** | **NEVER as raw inputs** *(see Leakage Warning below)* | `42.5 min`, `₹354.2`, `5.67 kWh`, `quality_label=1` |

> [!CAUTION]
> **Critical Data Leakage Fix (Models B, C & D):**  
> Early draft notes suggested using `processing_time` and `energy` as inputs to **Cost Prediction**, and `processing_time` as an input to **Energy Prediction**. At scheduling time, **actual `processing_time` and actual `energy_kwh` do not exist yet!** Training Cost/Energy models on *actual* `processing_time` creates severe **decision-time data leakage** and artificially inflated $R^2$ scores that fail in real scheduling.  
> **AMG-DM Solution:**  
> - **Option 1 (Direct Pre-Execution Prediction — Recommended Primary):** Predict Cost, Energy, and Quality directly from pre-execution features (`process`, `machine`, `material`, `quantity`, `complexity`, `speed_factor`, `hourly_cost`, `power_kw`, `tool_condition`, `workload`, `setup_time`).  
> - **Option 2 (Two-Stage Chained Prediction — Experimental Comparison):** Feed **Model A's out-of-fold / test-time predicted duration** $\hat{t}_{\text{proc}}$ (never actual $t_{\text{proc}}$!) into Cost/Energy models, alongside pre-execution features.

---

## 2. Detailed Design of the 4 ML Models

### Model A — Processing Time Prediction
- **Problem Type:** Supervised **Regression**
- **Target Variable:** `processing_time` (`float`, unit: `min`, strictly `>= 0`)
- **Required Pre-Execution Inputs / Features:**
  - *Categorical:* `process_id`, `machine_type`, `product_id`, `material_id`, `shift` *(optional `machine_id` only if fixed-factory; omit or regularize if generalizing to unseen machines)*
  - *Numeric:* `quantity`, `batch_size`, `complexity`, `material_hardness`, `machine_speed_factor`, `tool_condition`, `machine_workload`, `setup_time`
- **Leakage Risks:**
  - Must never include `cost`, `energy_kwh`, `quality_label`, or actual `end_time - start_time`.
- **Evaluation Metrics:** `MAE` (minutes — directly interpretable by factory planners), `RMSE` (penalizes large delay errors), `MAPE` (relative error %), and $R^2$.

---

### Model B — Cost Prediction
- **Problem Type:** Supervised **Regression**
- **Target Variable:** `cost` (`float`, unit: `INR`, strictly `>= 0`)
- **Required Pre-Execution Inputs / Features:**
  - *Categorical:* `process_id`, `machine_type`, `product_id`, `material_id`, `shift`
  - *Numeric:* `machine_hourly_cost`, `machine_power_kw`, `machine_speed_factor`, `quantity`, `batch_size`, `complexity`, `material_hardness`, `tool_condition`, `machine_workload`, `setup_time` *(plus optionally `material.unit_cost`, and optionally Stage-1 **predicted** $\hat{t}_{\text{proc}}$ from Model A—never actual `processing_time` or actual `energy_kwh`!)*
- **Leakage Risks:**
  - **High risk:** Including actual `processing_time` or actual `energy_kwh` leaks post-execution truth.
- **Evaluation Metrics:** `MAE` (in `INR`), `RMSE`, and $R^2$.

---

### Model C — Energy Consumption Prediction
- **Problem Type:** Supervised **Regression**
- **Target Variable:** `energy_kwh` (`float`, unit: `kWh`, strictly `>= 0`)
- **Required Pre-Execution Inputs / Features:**
  - *Categorical:* `process_id`, `machine_type`, `material_id`, `shift`
  - *Numeric:* `machine_power_kw`, `machine_speed_factor`, `quantity`, `batch_size`, `complexity`, `material_hardness`, `tool_condition`, `machine_workload`, `setup_time` *(plus optionally Stage-1 **predicted** $\hat{t}_{\text{proc}}$ from Model A—never actual `processing_time`!)*
- **Leakage Risks:**
  - **High risk:** Using actual `processing_time` or actual `cost` as an input feature.
- **Evaluation Metrics:** `MAE` (in `kWh`), `RMSE`, and $R^2$.

---

### Model D — Quality Risk Prediction
- **Problem Type:** Supervised **Binary Classification** (with calibrated risk probability $P(\text{defect}) \in [0, 1]$)
- **Target Variable:** `quality_label` (`0` = Acceptable, `1` = Defective / Rework Required)
- **Required Pre-Execution Inputs / Features:**
  - *Categorical:* `process_id`, `machine_type`, `product_id`, `material_id`, `shift`
  - *Numeric:* `complexity`, `material_hardness`, `machine_speed_factor`, `tool_condition`, `machine_workload`, `quantity`, `batch_size` *(plus optional `machine_age` / `reliability` from `machines.csv`)*
- **How Defects Must Be Modeled in Phase 4 (Non-Random Requirement):**
  - Defect labels **must not** be pure uniform random noise. Instead, defect probability must rise smoothly and stochastically with physical risk combinations—for example: **worn tool (`tool_condition < 0.45`) + high `complexity` (`>= 4`) + hard material (`Stainless Steel` / `Alloy Steel`) + high `machine_workload` / older machine**.
  - Because defects are typically rarer than acceptable runs (e.g., 5%–15% defect rate), Phase 9–10 must handle **class imbalance** carefully (stratified/grouped splits, class weights or threshold tuning).
- **Leakage Risks:**
  - Never use post-execution `processing_time` spikes, `cost`, or rework flags as inputs.
- **Evaluation Metrics:** `PR-AUC` (Precision-Recall AUC — critical for imbalanced defects), `ROC-AUC`, `F1-score` (on defective class `1`), `Precision`, `Recall`, and `Brier Score` (probability calibration).

---

## 3. Feature Summary Matrix

| Feature | Type | Model A (Time) | Model B (Cost) | Model C (Energy) | Model D (Quality) |
|---|---|---:|---:|---:|---:|
| `process_id` | Categorical | Yes | Yes | Yes | Yes |
| `machine_type` | Categorical | Yes | Yes | Yes | Yes |
| `product_id` | Categorical | Yes | Yes | Optional | Yes |
| `material_id` | Categorical | Yes | Yes | Yes | Yes |
| `shift` | Categorical | Yes | Yes | Yes | Yes |
| `quantity` / `batch_size` | Numeric | Yes | Yes | Yes | Yes |
| `complexity` | Numeric | Yes | Yes | Yes | Yes |
| `material_hardness` | Numeric | Yes | Yes | Yes | Yes |
| `machine_speed_factor` | Numeric | Yes | Yes | Yes | Yes |
| `machine_hourly_cost` | Numeric | No | **Yes** | No | No |
| `machine_power_kw` | Numeric | No | Optional | **Yes** | No |
| `tool_condition` | Numeric | Yes | Yes | Yes | **Yes** |
| `machine_workload` | Numeric | Yes | Yes | Yes | **Yes** |
| `setup_time` | Numeric | Yes | Yes | Yes | Optional |
| `predicted_time_hat` *(Stage-1 OOF only)* | Numeric | — | Optional | Optional | No |
| **Actual** `processing_time` / `cost` / `energy_kwh` | Target | **FORBIDDEN** | **FORBIDDEN** | **FORBIDDEN** | **FORBIDDEN** |
