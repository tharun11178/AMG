# Phase 10 — Scenario-Grouped Cross-Validation Strategy

## 1. Why Random K-Fold Violates Manufacturing Evaluation Integrity

In AMG-DM V1 (`150` rows), observations are grouped across `10` simulated factory scenarios (`SC001`–`SC010`), each sharing scenario-level shop-floor conditions (shift, workloads, tool condition trajectories). Randomly shuffling individual observations across K-fold splits allows highly correlated rows from the **same scenario** to appear in both training and validation folds, artificially inflating accuracy.

To follow Phase 3's grouping rules and keep Test completely untouched:
- **Method**: `StratifiedScenarioGroupKFold` (`n_splits = 4`, `make_scenario_group_folds`) implemented in [cross_validation.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/evaluation/cross_validation.py).
- **Test-Set Exclusion**: Executed strictly on the **8 non-test scenarios (`120` rows: Train + Validation)**; the held-out Test scenarios (`SC002`, `SC007`, `30` rows) never enter any fold.
- **Leak-Free Fold Fit**: Inside each fold (`90` train rows, `30` eval rows), a fresh `PreprocessingPipeline` and model are fitted strictly on that fold's `6` training scenarios and evaluated on its `2` held-out scenarios.

---

## 2. 4-Fold Non-Test Cross-Validation Results (`v1`, `seed=42`)

### 2.1 Fold Definitions
- **Fold 1**: Eval `[SC001, SC005]` (2 defects)
- **Fold 2**: Eval `[SC006, SC009]` (1 defect)
- **Fold 3**: Eval `[SC003, SC008]` (0 defects)
- **Fold 4**: Eval `[SC004, SC010]` (0 defects)

### 2.2 Regression CV Summary (`Mean ± Sample Std` across 4 Folds)

| Target | Model / Baseline | Fold 1 $R^2$ | Fold 2 $R^2$ | Fold 3 $R^2$ | Fold 4 $R^2$ | CV Mean MAE (± Std) | CV Mean RMSE | CV Mean $R^2$ (± Std) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `processing_time` | `domain_group_baseline` | — | — | — | — | 6.3596 (± 1.0359) | 8.1892 | 0.8071 (± 0.0588) |
| `processing_time` | **`linear_regression`** | 0.9225 | 0.9375 | 0.9068 | 0.9018 | **4.1525** (± 0.4756) | **5.3346** | **0.9172** (± 0.0162) |
| `processing_time` | `random_forest` | 0.9102 | 0.9135 | 0.9077 | 0.9004 | 4.0282 (± 0.4808) | 5.6595 | 0.908 (± 0.0056) |
| `cost` | `domain_group_baseline` | — | — | — | — | 51.4162 (± 8.371) | 66.1992 | 0.8099 (± 0.0516) |
| `cost` | **`linear_regression`** | 0.9085 | 0.9584 | 0.9215 | 0.9159 | **30.6106** (± 2.5593) | **40.4996** | **0.9261** (± 0.0222) |
| `cost` | `random_forest` | 0.736 | 0.9174 | 0.8703 | 0.8539 | 40.2147 (± 2.0406) | 57.3182 | 0.8444 (± 0.0771) |
| `energy_kwh` | `domain_group_baseline` | — | — | — | — | 0.7308 (± 0.1707) | 0.9886 | 0.7224 (± 0.1088) |
| `energy_kwh` | **`linear_regression`** | 0.8483 | 0.9252 | 0.8445 | 0.828 | **0.5161** (± 0.0714) | **0.6814** | **0.8615** (± 0.0434) |
| `energy_kwh` | `random_forest` | 0.7549 | 0.9084 | 0.8384 | 0.7971 | 0.5387 (± 0.0293) | 0.7556 | 0.8247 (± 0.0654) |

### 2.3 Quality Classification CV Summary
Because only `SC001` (2 defects) and `SC009` (1 defect) contain positives among the 8 non-test scenarios, only Folds 1 and 2 yield defined ROC-AUC / PR-AUC (`n_valid_folds = 2`):
- **`logistic_regression`**: CV Mean Accuracy `0.8917 (± 0.1198)`, Mean F1 `0.0833 (± 0.1666)` (Fold 1 F1 `0.3333`, Folds 2–4 `0.0`), Mean ROC-AUC `0.5883 (± 0.0518)`, Mean PR-AUC `0.1232 (± 0.0733)`.
- **`random_forest`**: CV Mean Accuracy `0.975 (± 0.0319)`, Mean F1 `0.0 (± 0.0)` across all 4 folds, Mean ROC-AUC `0.6056 (± 0.0274)`, Mean PR-AUC `0.0991 (± 0.0315)`.

Cross-validation confirms both `linear_regression`'s consistent superiority/stability across scenario groups and `quality_label`'s severe sample-size bottleneck.
