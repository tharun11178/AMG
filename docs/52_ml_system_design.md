# Phase 9 — Machine Learning System Design

## 1. Overview and Role in AMG-DM

Phase 9 builds the **Machine Learning (ML) Prediction System** for **AMG-DM (Adaptive Manufacturing Genome for Dynamic Manufacturing)**. Using the cleaned and validated manufacturing datasets from Phase 5 (`data/processed/v1/`) and schema contracts aligned with Phases 2–3, Phase 9 trains predictive models for four manufacturing outcomes:

1. **Processing Time** (`processing_time`, minutes — Regression)
2. **Manufacturing Cost** (`cost`, INR — Regression)
3. **Energy Consumption** (`energy_kwh`, kWh — Regression)
4. **Quality Risk** (`quality_label`, binary `0`/`1` — Classification)

Phase 9 sits cleanly between **Phase 8 (Factory Simulation & Execution Environment)** and **Phase 10 (Advanced Model Comparison, Selection, Tuning & Scheduling Integration)**. In Phase 9, we build the complete modular ML architecture, enforce strict data-leakage prevention, train two distinct baseline algorithms per target, save reusable model/preprocessor artifacts, and expose a reusable `PredictionService`. We intentionally do **not** declare a final production winner or tune hyperparameters aggressively—that belongs to Phase 10.

---

## 2. Architectural Principles

### 2.1 Decision-Time Prediction Boundary
Models predict manufacturing outcomes **before execution starts**, using only information available at scheduling/dispatch time:
- Operation attributes (`quantity`, `operation_complexity`, `setup_time`, `batch_size`, `process_id`, `process_category`)
- Machine state & specs (`machine_speed_factor`, `machine_hourly_cost`, `machine_power_kw`, `machine_workload`, `machine_type`, `machine_reliability`, `machine_availability`, `machine_age`)
- Product & Material specs (`product_complexity`, `product_weight_kg`, `material_type`, `material_hardness`, `material_density`)
- Tooling & Compatibility (`tool_condition`, `tool_remaining_life`, `compatibility_score`, `capability_level`, `shift`)

### 2.2 Pure-Python Deterministic Implementation
In this project environment, compiled C-extension ML libraries (`scikit-learn`, `scipy`, `joblib`, and `numpy`/`pandas` `.pyd` binaries under Windows Application Control inside the sandbox) are unavailable or blocked. Rather than compromising reproducibility or adding fragile external dependencies, `src/ml/` implements deterministic, mathematically transparent pure-Python equivalents:
- **LinearRegressionModel**: Closed-form L2-regularized Ridge Regression solved via Gaussian elimination with partial pivoting (`_solve_linear_system`), regularization `ridge_alpha = 1.0`.
- **LogisticRegressionModel**: L2-regularized binary Logistic Regression (`balanced = True` inverse-class-frequency weighting, `learning_rate = 0.1`, `epochs = 600`, `l2_penalty = 0.05`) trained via batch gradient descent.
- **RandomForestRegressorModel / RandomForestClassifierModel**: Ensembles of CART decision trees (`n_estimators = 40`, `rf_max_depth = 6`, `rf_min_samples_leaf = 2`, seeded feature subsampling) minimizing variance (MSE) for regression and Gini impurity for classification.

### 2.3 Modular Package Layout (`src/ml/`)

```text
src/ml/
├── config/
│   └── ml_config.py               # MLConfig dataclass, feature lists, target specs, forbidden columns
├── preprocessing/
│   ├── data_loader.py             # Loads Phase 5 cleaned CSVs + joins entity attributes + scenario split
│   ├── feature_selector.py        # DataLeakageError guard + X/y extraction
│   ├── feature_encoder.py         # NumericTransformer (median impute + z-score) & CategoricalOneHotEncoder
│   └── preprocessing_pipeline.py  # Combined PreprocessingPipeline (fit on train only)
├── models/
│   ├── base_models.py             # Pure-Python Linear, Logistic, CART Tree, Random Forest models
│   ├── processing_time_model.py   # Model builders for processing_time
│   ├── cost_model.py              # Model builders for cost
│   ├── energy_model.py            # Model builders for energy_kwh
│   └── quality_model.py           # Model builders for quality_label
├── evaluation/
│   ├── regression_metrics.py      # MAE, RMSE, R2
│   └── classification_metrics.py  # Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix
├── explainability/
│   └── feature_importance.py      # Tree impurity / linear weight magnitude + permutation importance
├── training/
│   ├── model_registry.py          # Saves/loads model.pkl, preprocessor.pkl, metadata.json, feature_importance.json
│   ├── train_regression.py        # Regression training & evaluation helper
│   ├── train_classification.py    # Classification training & evaluation helper
│   └── training_pipeline.py       # End-to-end CLI & API orchestrator
└── prediction/
    ├── base_predictor.py          # Schema/type/NaN validation + PredictionInputError
    ├── processing_time_predictor.py
    ├── cost_predictor.py
    ├── energy_predictor.py
    ├── quality_predictor.py
    └── prediction_service.py      # Unified reusable PredictionService facade
```

---

## 3. Data Provenance and Limitations Notice

All training, validation, and test records come from the **V1 synthetic manufacturing dataset** (`data/processed/v1/`), containing **150 observations across 10 simulation scenarios**. Consequently:
- Reported accuracies and $R^2$ values demonstrate pipeline correctness and synthetic predictability rather than physical factory deployment generalization.
- Because V1 contains only **6 quality defects total** across all 150 rows, binary defect classification suffers from severe small-sample positive scarcity—documented transparently in [58_ml_evaluation_baseline_report.md](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/docs/58_ml_evaluation_baseline_report.md).
