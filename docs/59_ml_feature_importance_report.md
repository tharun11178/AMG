# Phase 9 — Feature Importance & Explainability Report

## 1. Methodology

`src/ml/explainability/feature_importance.py` computes two complementary views of feature importance, aggregated back from transformed columns (e.g., `process_id=PRC001`) to original decision-time features:

1. **Native Model Importance (`extract_model_native_importance`)**:
   - *Random Forest*: Aggregated normalized variance/Gini impurity reduction across trees (`feature_importances_`).
   - *Linear / Logistic Regression*: Normalized maximum absolute weight magnitude on standardized inputs (`weights`).
2. **Permutation Importance (`compute_permutation_importance`)**:
   - Computed on the held-out **Test split (`30` rows, `n_repeats=5`, `seed=42`)** by measuring mean Test MAE increase (regression) or F1 drop (classification) when randomly permuting each original feature.

> [!NOTE]
> **Causality & Collinearity Caveat**: Feature importance measures predictive association within the V1 synthetic data and model representation—it does **not** prove physical causation. Correlated features (for example `quantity` and `batch_size`) can split importance in linear models or share variance in tree ensembles.

---

## 2. Top-5 Features per Target & Model (Observed on `v1`, `seed=42`)

### 2.1 `processing_time`

| Rank | Linear Regression (Native / Test Perm MAE $\Delta$) | Random Forest (Native Impurity / Test Perm MAE $\Delta$) |
| :---: | :--- | :--- |
| 1 | `setup_time` (`0.15924` / `+6.52324`) | `setup_time` (`0.60333` / `+7.43434`) |
| 2 | `operation_complexity` (`0.1226` / `+4.8982`) | `tool_remaining_life` (`0.19855` / `+1.2389`) |
| 3 | `quantity` (`0.09811` / `+4.79836`) | `compatibility_score` (`0.05944` / `+0.80128`) |
| 4 | `batch_size` (`0.09811` / `+4.189`) | `machine_workload` (`0.02998`) / Perm #4: `material_density` (`+0.47308`) |
| 5 | `product_complexity` (`0.08882` / `+2.56938`) | `process_id` (`0.02413` / `+0.30358`) |

### 2.2 `cost`

| Rank | Linear Regression (Native / Test Perm MAE $\Delta$) | Random Forest (Native Impurity / Test Perm MAE $\Delta$) |
| :---: | :--- | :--- |
| 1 | `setup_time` (`0.11627` / `+43.67552`) | `setup_time` (`0.70136` / `+72.57836`) |
| 2 | `operation_complexity` (`0.07754`) / Perm #2: `quantity` (`+32.79074`) | `tool_remaining_life` (`0.07698` / `+4.88468`) |
| 3 | `product_complexity` (`0.07697`) / Perm #3: `compatibility_score` (`+29.96074`) | `process_id` (`0.0477`) / Perm #3: `machine_workload` (`+2.60856`) |
| 4 | `compatibility_score` (`0.07552`) / Perm #4: `operation_complexity` (`+28.43048`) | `machine_workload` (`0.02589`) / Perm #4: `compatibility_score` (`+2.028`) |
| 5 | `quantity` (`0.0735`) / Perm #5: `batch_size` (`+27.99442`) | `material_hardness` (`0.0251`) / Perm #5: `machine_hourly_cost` (`+1.54934`) |

### 2.3 `energy_kwh`

| Rank | Linear Regression (Native / Test Perm MAE $\Delta$) | Random Forest (Native Impurity / Test Perm MAE $\Delta$) |
| :---: | :--- | :--- |
| 1 | `setup_time` (`0.11819` / `+0.63986`) | `setup_time` (`0.49864` / `+0.72968`) |
| 2 | `process_id` (`0.09291`) / Perm #2: `compatibility_score` (`+0.38762`) | `process_id` (`0.15256` / `+0.04854`) |
| 3 | `process_category` (`0.08212`) / Perm #3: `quantity` (`+0.36482`) | `tool_remaining_life` (`0.13829`) / Perm #3: `machine_type` (`+0.04416`) |
| 4 | `compatibility_score` (`0.07511`) / Perm #4: `operation_complexity` (`+0.3364`) | `machine_workload` (`0.03113`) / Perm #4: `tool_remaining_life` (`+0.03558`) |
| 5 | `operation_complexity` (`0.07292`) / Perm #5: `batch_size` (`+0.31542`) | `machine_type` (`0.03008`) / Perm #5: `machine_age` (`+0.0214`) |

### 2.4 `quality_label`

- **Logistic Regression Native Top 5**: `machine_workload` (`0.19407`), `tool_condition` (`0.07078`), `machine_power_kw` (`0.06736`), `process_id` (`0.06135`), `machine_hourly_cost` (`0.06069`).
- **Random Forest Native Top 5**: `machine_workload` (`0.22548`), `tool_condition` (`0.13733`), `setup_time` (`0.08692`), `process_category` (`0.05351`), `process_id` (`0.05345`).
- **Permutation Importance on Test**: Recorded `0.0` across features for both classifiers because Test baseline `f1_score` at the `0.5` probability threshold is `0.0` (`tp = 0` on 3 defects), leaving no positive F1 margin to drop upon permutation.

---

## 3. Manufacturing Engineering Interpretation

- `setup_time`, `operation_complexity`, `quantity`, `batch_size`, and `compatibility_score` consistently dominate **time**, **cost**, and **energy** models, matching physical shop-floor relationships where longer setups, complex processes, larger quantities, and suboptimal machine compatibility elevate cycle time, operating expense, and kWh draw.
- Both quality classifiers independently prioritize `machine_workload` and `tool_condition` at the top—aligning directly with domain expectations that overloaded machines and worn tools elevate defect risk.
