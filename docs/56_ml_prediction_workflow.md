# Phase 9 — ML Prediction Workflow

## 1. Reusable Inference Architecture (`PredictionService`)

Phase 9 decouples training from inference so downstream scheduling, simulation, and Phase 10 comparison components can request predictions on arbitrary unseen candidate `(operation, machine, tool, product, material, shift)` combinations without retraining models.

The entry point is `PredictionService` in [prediction_service.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/prediction/prediction_service.py), which composes four dedicated wrappers inheriting from `BaseTargetPredictor` ([base_predictor.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/prediction/base_predictor.py)):
- `ProcessingTimePredictor`
- `CostPredictor`
- `EnergyPredictor`
- `QualityPredictor`

---

## 2. Step-by-Step Inference Flow

1. **Artifact Loading (`__init__`)**: Loads saved `model.pkl`, fitted `preprocessor.pkl`, and `metadata.json` (which records the exact `feature_list` and `data_provenance`) from `artifacts/ml_models/<target>/<model_name>/`.
2. **Batch Normalization (`_as_batch`)**: Accepts either a single feature dictionary (`Dict[str, Any]`) or a batch list (`List[Dict[str, Any]]`).
3. **Input Validation (`validate_and_prepare_inputs`)**:
   - Rejects empty batches (`PredictionInputError`).
   - Ensures every row is a `dict` and contains all 24 `expected_features` from `metadata.json`.
   - Validates that numeric features are numeric (excluding `bool`) and finite (rejecting `NaN`/`Inf` or non-numeric strings with `PredictionInputError`). Allows explicit `None` values, which are handled by the fitted training median imputer.
   - Strips any accidentally supplied `FORBIDDEN_TARGET_COLUMNS` so they never influence predictions.
4. **Identical Transformation**: Applies `self.preprocessor.transform(prepared)` using training-fitted imputation statistics, z-score scales, and one-hot category vocabularies (unseen categories safely map to all-zeros).
5. **Prediction & Post-Processing**: Computes predictions and returns clean JSON-serializable dictionaries with explicit units and `model_name`.

---

## 3. Usage Example

```python
from pathlib import Path
from src.ml.prediction.prediction_service import PredictionService

service = PredictionService(
    artifacts_dir=Path("artifacts/ml_models"),
    regression_model_name="random_forest",
    classification_model_name="logistic_regression",
)

candidate_operation = {
    "quantity": 12,
    "operation_complexity": 3,
    "setup_time": 18.5,
    "batch_size": 12,
    "machine_speed_factor": 1.15,
    "machine_hourly_cost": 450.0,
    "machine_power_kw": 12.0,
    "machine_workload": 0.45,
    "machine_reliability": 0.96,
    "machine_availability": 0.94,
    "machine_age": 4,
    "product_complexity": 3,
    "product_weight_kg": 4.2,
    "material_hardness": 210.0,
    "material_density": 7.85,
    "tool_condition": 0.85,
    "tool_remaining_life": 120.0,
    "compatibility_score": 0.92,
    "capability_level": 3,
    "process_id": "PRC001",
    "process_category": "machining",
    "machine_type": "CNC_MILL",
    "material_type": "STEEL",
    "shift": "DAY",
}

all_outcomes = service.predict_all(candidate_operation)
# Returns:
# [{
#   "predicted_processing_time_min": ...,
#   "predicted_cost_inr": ...,
#   "predicted_energy_kwh": ...,
#   "predicted_quality_label": 0 or 1,
#   "quality_risk_probability": float in [0.0, 1.0],
#   "unit": ...,
#   "model_name": ...
# }]
```
