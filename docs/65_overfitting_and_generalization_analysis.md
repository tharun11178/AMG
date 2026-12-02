# Phase 10 — Overfitting & Generalization Analysis

## 1. Multi-Metric Generalization Framework

In [overfitting_analysis.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/evaluation/overfitting_analysis.py), models are never judged by a single metric alone. We combine:
1. **Training vs Validation vs Test MAE & RMSE gaps and inflation ratios** ($\text{MAE}_{\text{val}} / \text{MAE}_{\text{train}}$, $\text{MAE}_{\text{test}} / \text{MAE}_{\text{train}}$)
2. **$R^2$ drop** ($\Delta R^2_{\text{val}} = R^2_{\text{train}} - R^2_{\text{val}}$, $\Delta R^2_{\text{test}} = R^2_{\text{train}} - R^2_{\text{test}}$)
3. **Cross-validation spread** (4-fold Scenario-Grouped CV mean $R^2$ & std)
4. **Classification generalization gaps** (Train vs Test F1 and ROC-AUC collapse)

---

## 2. Observed Regression Generalization Gaps (`v1`, `seed=42`)

| Target | Model | Train $R^2$ | Val $R^2$ | Test $R^2$ | CV Mean $R^2$ (± Std) | $\text{Val}/\text{Train}$ MAE Ratio | $\text{Test}/\text{Train}$ MAE Ratio | Multi-Metric Diagnosis |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `processing_time` | `linear_regression` | 0.9528 | 0.9064 | 0.935 | 0.9172 (± 0.0162) | 1.424 | 1.154 | `well_generalized` |
| `processing_time` | `random_forest` | 0.9768 | 0.8467 | 0.9159 | 0.908 (± 0.0056) | **2.809** | **2.037** | `moderate_overfitting_variance` |
| `cost` | `linear_regression` | 0.9592 | 0.9203 | 0.9501 | 0.9261 (± 0.0222) | 1.662 | 1.001 | `well_generalized` |
| `cost` | `random_forest` | 0.9658 | 0.8344 | 0.9317 | 0.8444 (± 0.0771) | **2.666** | 1.368 | `mild_validation_gap_stable_test` |
| `energy_kwh` | `linear_regression` | 0.9364 | 0.8221 | 0.9341 | 0.8615 (± 0.0434) | 2.115 | 0.901 | `mild_validation_gap_stable_test` |
| `energy_kwh` | `random_forest` | 0.9497 | 0.7462 | 0.9186 | 0.8247 (± 0.0654) | **3.066** | 1.283 | `mild_validation_gap_stable_test` |

### Key Observations
- **Why Random Forest Shows Higher Variance**: With only `90` training rows spanning `36` transformed dimensions, `RandomForestRegressor` memorizes fine-grained training splits (`Train R² = 0.9768` on time), causing its MAE to jump `2.809x` on Validation and `2.037x` on Test for `processing_time`, and inflating CV std (`± 0.0771` vs `± 0.0222` on `cost`).
- **Why Validation Errors Exceed Test Errors**: Validation contains only two scenarios (`SC004`, `SC008`, `30` rows total). Small 2-scenario partitions naturally exhibit higher variance across synthetic runs, highlighting why 4-fold Scenario-Grouped CV (`120` rows) provides a steadier check than a single 30-row split.
- **No Underfitting in Regressors**: Both families beat all baselines cleanly (`R² > 0.91` on Test), confirming genuine predictive structure without high-bias underfitting.

---

## 3. Observed Classification Generalization (`quality_label`)

| Model | Train F1 | Test F1 | Train ROC-AUC | Test ROC-AUC | $\Delta$ ROC-AUC | Multi-Metric Diagnosis |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `logistic_regression` | 0.3158 | 0.0 | 0.9808 | 0.7531 | 0.2277 | `positive_class_threshold_collapse_under_scarcity` |
| `random_forest` | **0.8571** | **0.0** | **1.0** | **0.3951** | **0.6049** | `severe_minority_overfitting` |

- **`random_forest` exhibits textbook severe minority-class overfitting**: it isolates the `3` positive training defects cleanly (`Train ROC-AUC = 1.0`, `F1 = 0.8571`), only to degrade worse than random guessing (`Test ROC-AUC = 0.3951`) on unseen Test scenario `SC007`.
- **`logistic_regression` shows moderate regularization resilience** (`Test ROC-AUC = 0.7531`), yet still fails threshold-based detection (`F1 = 0.0`) because 3 positive training rows cannot calibrate a `0.5` probability cutoff reliably.
