# Phase 9 — ML Training Workflow

## 1. End-to-End Pipeline Orchestration

The training pipeline is executed via [training_pipeline.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/training/training_pipeline.py):

```bash
python -m src.ml.training.training_pipeline --version v1 --seed 42
```

Inside `run_training_pipeline(config: MLConfig)`, the workflow proceeds through seven deterministic stages:

1. **Enriched Data Loading**: `load_enriched_observations()` loads Phase 5 cleaned CSVs from `data/processed/v1/` via Phase 6's schema-validated loader and joins each observation with pre-execution machine, product, material, process, tool, and compatibility attributes (yielding **150 rows**).
2. **Stratified Scenario-Grouped Split**: `split_by_scenario(..., train_ratio=0.60, val_ratio=0.20, random_seed=42)` partitions entire `scenario_id` groups across Train (`60%`), Validation (`20%`), and Test (`20%`) so rows from the same simulated scenario never straddle splits:
   - **Train**: `90` rows (`6` scenarios: `SC001, SC003, SC005, SC006, SC009, SC010` — `3` defects)
   - **Validation**: `30` rows (`2` scenarios: `SC004, SC008` — `0` defects)
   - **Test**: `30` rows (`2` scenarios: `SC002, SC007` — `3` defects)
3. **Target & Feature Extraction (`select_features_and_target`)**: Extracts the 24 approved decision-time features (`X`) and single target vector (`y`), raising `DataLeakageError` if any identifier or target column appears in `X`.
4. **Leakage-Free Preprocessing Fit**: Initializes a fresh `PreprocessingPipeline` per `(target, model)` run, calls `.fit_transform(x_train)` **only on training data**, and calls `.transform()` on `x_val` and `x_test`.
5. **Model Training**:
   - **Regression Targets** (`processing_time`, `cost`, `energy_kwh`) via `train_and_evaluate_regressor()`:
     - `linear_regression`: `LinearRegressionModel(alpha=1.0)`
     - `random_forest`: `RandomForestRegressorModel(n_estimators=40, max_depth=6, min_samples_leaf=2, random_seed=42)`
   - **Classification Target** (`quality_label`) via `train_and_evaluate_classifier()`:
     - `logistic_regression`: `LogisticRegressionModel(learning_rate=0.1, epochs=600, l2_penalty=0.05, balanced=True)`
     - `random_forest`: `RandomForestClassifierModel(n_estimators=40, max_depth=6, min_samples_leaf=2, random_seed=42)`
6. **Evaluation & Explainability**: Computes train, validation, and test metrics (`MAE`, `RMSE`, `R²` for regression; `Accuracy`, `Precision`, `Recall`, `F1`, `ROC-AUC`, `Confusion Matrix` for classification), extracts native model importances (`extract_model_native_importance`), and evaluates permutation importance on the held-out Test split (`compute_permutation_importance`, `n_repeats=5`, `random_seed=42`).
7. **Artifact & Report Serialization**: Saves per-model artifacts under `artifacts/ml_models/` and writes consolidated reports to:
   - `artifacts/ml_reports/training_report.json`
   - `artifacts/ml_reports/training_summary.md`

---

## 2. Reproducibility Guarantees

- `MLConfig.random_seed = 42` controls scenario shuffling inside `split_by_scenario()`, bootstrap sampling and feature subspace selection inside Random Forest ensembles, and permutation shuffling during explainability evaluation.
- Running `run_training_pipeline` with identical config and `seed=42` yields byte-identical JSON metrics, identical feature importance rankings, and deterministic predictions across runs.
