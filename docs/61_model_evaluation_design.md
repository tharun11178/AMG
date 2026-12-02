# Phase 10 — Model Evaluation & Selection Design

## 1. Objective & Scope

Phase 10 evaluates, compares, validates, and selects reliable Machine Learning models from Phase 9 for independent prediction of four manufacturing outcomes in **AMG-DM**:
1. `processing_time` (minutes, Regression)
2. `cost` (INR, Regression)
3. `energy_kwh` (kWh, Regression)
4. `quality_label` (binary `0`/`1`, Classification)

Phase 10 establishes **independent target-by-target model selection**, saves approved bundles under `artifacts/ml_models/selected/`, logs all candidate/evaluated/selected/rejected decisions in `artifacts/ml_models/model_registry.json`, and generates plots/reports under `artifacts/ml_reports/phase10/`.

---

## 2. Phase 9 Integrity Audit & Findings

Before running Phase 10 evaluations, Phase 9 models, datasets, split isolation, and prediction wrappers were inspected:
1. **Saved Artifacts Verified**: All 8 candidate models (`linear_regression`/`logistic_regression` & `random_forest` across 4 targets) exist under `artifacts/ml_models/`, load deterministically, contain `24` approved decision-time features, and pass `validate_no_data_leakage()`.
2. **Audit Finding 1 — `data_loader.py` Docstring vs. V1 Order Structure**: `split_by_scenario()` guarantees strict disjointness on `scenario_id` (`train=6`, `val=2`, `test=2` scenarios; zero overlap). However, `v1` simulates `10` scenarios over the same `5` base orders (`150` observations total), causing `order_id` overlap (`train&val=5`, `train&test=4`, `val&test=4`). Scenario-grouped splitting remains appropriate because scenario identity captures distinct factory operating regimes; the inaccurate docstring claim is formally documented without silently altering the Phase 3/9 split strategy.
3. **Audit Finding 2 — `PredictionService.predict_all` Metadata Collision**: Merging per-target dicts overwrote single `'unit'` / `'model_name'` keys; Phase 10 extends `PredictionService` with non-colliding `"models"` provenance and adds `PredictionService.from_selected(...)` while keeping Phase 9 interfaces backwards-compatible.

---

## 3. Data Integrity & Evaluation Architecture (`src/ml/evaluation/`)

- **`regression_evaluator.py`**: MAE, RMSE, $R^2$, Median Absolute Error (MedAE), and zero/near-zero-guarded MAPE.
- **`classification_evaluator.py`**: Accuracy, Precision, Recall, F1, Confusion Matrix, ROC-AUC, Precision-Recall AUC (PR-AUC), ROC/PR curve coordinates, and error cost implications.
- **`baseline_models.py`**: `MeanRegressorBaseline`, `MedianRegressorBaseline`, `DomainProcessGroupBaseline`, and `MajorityClassBaseline` (fitted strictly on training partitions).
- **`cross_validation.py`**: 4-Fold Stratified Scenario-Grouped Cross-Validation (`run_scenario_group_cv`) restricted strictly to **non-test rows** (`train + val = 8 scenarios, 120 rows`), leaving the `30` Test rows completely isolated from CV selection.
- **`overfitting_analysis.py`**, **`residual_analysis.py`**, **`error_analysis.py`**: Multi-metric Train/Val/Test gap diagnosis, signed residual statistics (`Residual = Actual - Predicted`), and subgroup breakdowns with `n < 5` reliability warnings.
- **`model_comparison.py`** & **`model_selection.py`**: Multi-criteria selection (incorporating an explicit rejection gate `"No reliable model selected for this prediction task."` when classifiers fail unseen defect detection).
- **`evaluation_visualization.py`**: Pure-Python `.svg` charts under `artifacts/ml_reports/phase10/`.

---

## 4. Research Integrity Safeguards

All metrics reported in Phase 10 come strictly from the **synthetic V1 dataset (`150` observations)**. Neither high $R^2$ on synthetic linear physics equations nor ranking signals on rare synthetic defects imply physical shop-floor readiness without external empirical validation.
