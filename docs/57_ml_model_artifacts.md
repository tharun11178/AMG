# Phase 9 — Saved Model Artifacts & Metadata Registry

## 1. Artifact Directory Structure

Every trained `(target, model_name)` pair is serialized deterministically by [model_registry.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/training/model_registry.py) under `artifacts/ml_models/` alongside consolidated run reports under `artifacts/ml_reports/`:

```text
artifacts/
├── ml_models/
│   ├── processing_time/
│   │   ├── linear_regression/
│   │   │   ├── model.pkl
│   │   │   ├── preprocessor.pkl
│   │   │   ├── metadata.json
│   │   │   └── feature_importance.json
│   │   └── random_forest/
│   │       ├── model.pkl
│   │       ├── preprocessor.pkl
│   │       ├── metadata.json
│   │       └── feature_importance.json
│   ├── cost/
│   │   ├── linear_regression/...
│   │   └── random_forest/...
│   ├── energy/
│   │   ├── linear_regression/...
│   │   └── random_forest/...
│   └── quality/
│       ├── logistic_regression/...
│       └── random_forest/...
└── ml_reports/
    ├── training_report.json
    └── training_summary.md
```

---

## 2. Contents of Each Saved File

1. **`model.pkl`**: Python pickle of the fitted model instance (`LinearRegressionModel`, `LogisticRegressionModel`, `RandomForestRegressorModel`, or `RandomForestClassifierModel`).
2. **`preprocessor.pkl`**: Python pickle of the exact `PreprocessingPipeline` fitted exclusively on the training rows for that split (`transformed_feature_count = 36` on `v1`: 19 standardized numeric features + 17 one-hot categorical indicators). Saving the preprocessor prevents training-serving skew during inference.
3. **`metadata.json`**: Full provenance and audit manifest including:
   - `model_name`, `model_version` (`"0.1.0-phase9"`)
   - `target_name` and `target_definition` (`task_type`, `unit`, `description`)
   - `feature_list` (24 exact approved decision-time column names)
   - `transformed_feature_count` (`36`)
   - `dataset_version` (`"v1"`), `data_provenance` (`"synthetic"`)
   - `random_seed` (`42`), `training_timestamp_utc`
   - `training_configuration` (hyperparameters and directories)
   - `split_metadata` (scenario IDs and row/defect counts for Train/Val/Test)
   - `metrics` (`train`, `validation`, `test`)
4. **`feature_importance.json`**: Both `native_importance` (tree impurity / normalized linear coefficient magnitudes) and `permutation_importance` (evaluated on the held-out Test split).

---

## 3. Loading Saved Models

`load_model_artifacts(artifacts_dir, target_name, model_name)` reloads `model.pkl`, `preprocessor.pkl`, and `metadata.json` atomically into a dictionary consumed by `BaseTargetPredictor` subclasses and `PredictionService`.
