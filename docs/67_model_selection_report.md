# Phase 10 — Model Selection Report

## 1. Independent Target-by-Target Selection Policy

Phase 10 evaluates each manufacturing target **independently** using multi-criteria gates rather than a single metric or blanket algorithm choice. Artifacts for approved winners are saved under `artifacts/ml_models/selected/` (preserving Phase 9 candidates untouched) and logged in [model_registry.json](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/artifacts/ml_models/model_registry.json).

---

## 2. Final Selection Summary

| Prediction Target | Task Type | Candidate Models | Selection Status | **Approved Model** | Primary Justification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `processing_time` (minutes) | Regression | `linear_regression`, `random_forest` | **`selected`** | **`linear_regression`** | Best Test MAE (`3.4767` vs `3.9711`), Test RMSE (`4.5917` vs `5.2223`), Test $R^2$ (`0.935` vs `0.9159`), higher CV mean $R^2$ (`0.9172` vs `0.908`), `well_generalized` gap, & fast deterministic inference. |
| `cost` (INR) | Regression | `linear_regression`, `random_forest` | **`selected`** | **`linear_regression`** | Best Test MAE (`21.6877` vs `26.0742`), Test RMSE (`30.123` vs `35.2297`), Test $R^2$ (`0.9501` vs `0.9317`), much lower CV std (`±0.0222` vs `±0.0771`), & linear additivity matches cost structure. |
| `energy_kwh` (kWh) | Regression | `linear_regression`, `random_forest` | **`selected`** | **`linear_regression`** | Best Test MAE (`0.3022` vs `0.3406`), Test RMSE (`0.4127` vs `0.4588`), Test $R^2$ (`0.9341` vs `0.9186`), superior CV $R^2$ (`0.8615 ± 0.0434` vs `0.8247 ± 0.0654`). |
| `quality_label` (`0`/`1`) | Classification | `logistic_regression`, `random_forest` | **`no_reliable_model_selected`** | **None (`No reliable model selected for this prediction task.`)** | Both models achieve **Test Precision = 0.0, Recall = 0.0, F1 = 0.0** at cutoff `0.5` (missing all `3 / 3` unseen test defects), adding zero positive defect detection over the majority-class baseline due to V1 defect scarcity (`6 / 150` rows). |

---

## 3. Why `random_forest` Was Rejected Across Targets

1. **Higher Variance on Small Training Data (`n = 90`)**: Tree partitions over `36` features memorize training idiosyncrasies (`processing_time` Train $R^2 = 0.9768$ dropping to Val $R^2 = 0.8467$, `cost` CV $R^2$ std `0.0771`), failing to beat Ridge Linear Regression on unseen scenarios.
2. **Smooth Linear/Additive Physics in V1**: V1 synthetic generation combines continuous linear effects (setup duration, speed factor, power rate, machine hourly cost) where Ridge regression interpolates smoothly into higher/lower ranges without axis-aligned step-function clipping.
3. **Downstream Phase 11 Suitability**: Closed-form dot-product inference in `LinearRegressionModel` executes microseconds-fast across thousands of candidate schedule chromosomes inside Phase 11 Genetic Algorithm optimization, with transparent feature weights.
4. **Quality Classification Overfitting**: `RandomForestClassifier` achieved `Train F1 = 0.8571, ROC-AUC = 1.0` on just 3 positive defects and collapsed to `Test ROC-AUC = 0.3951`.

---

## 4. Model Registry Lifecycle (`model_registry.json`)

The consolidated registry records all **8** evaluated models with explicit `lifecycle_status` (`selected` = 3, `rejected` = 5), full split & CV metrics, artifact paths, and documented selection/rejection reasons.

---

## 5. Honest Non-Selection Note for `quality_label` & Path Forward

Although `logistic_regression` showed encouraging probability ranking on Test (`ROC-AUC = 0.7531`, `PR-AUC = 0.5167`) without extreme memorization, **Phase 10 refuses to approve a quality model that catches `0%` of defects (`FN = 3, TP = 0`)**. Safe integration awaits a larger, defect-enriched synthetic V2 dataset (targeted data augmentation / balanced defect scenarios + calibrated probability threshold tuning in future evaluation).
