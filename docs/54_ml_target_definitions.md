# Phase 9 — ML Target Variable Definitions

All prediction targets are centrally cataloged in `TARGET_DEFINITIONS` inside [ml_config.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/config/ml_config.py) and trained independently so each target has dedicated preprocessing state, model artifacts, and evaluation metrics.

---

## 1. Summary of Target Variables

| Target Column | Artifact Folder | Task Type | Unit / Encoding | Physical Meaning |
| :--- | :--- | :--- | :--- | :--- |
| `processing_time` | `processing_time` | Regression | `minutes` (`>= 0.0`) | Actual duration of a manufacturing operation from start to completion. |
| `cost` | `cost` | Regression | `INR` (`>= 0.0`) | Actual simulated manufacturing cost including machine run rate, tool wear, and consumables. |
| `energy_kwh` | `energy_kwh` (`energy/`) | Regression | `kWh` (`>= 0.0`) | Actual simulated electrical energy consumed during setup and active machining. |
| `quality_label` | `quality_label` (`quality/`) | Binary Classification | `0` = Acceptable quality, `1` = Quality issue / defect | Binary quality outcome observed after executing the operation. |

---

## 2. Target-Specific Modeling & Output Notes

### 2.1 `processing_time` (Regression)
- **Wrapper**: `ProcessingTimePredictor` ([processing_time_predictor.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/prediction/processing_time_predictor.py))
- **Inference Post-Processing**: Clamped to `max(0.1, float(pred))` and rounded to 3 decimal places (`predicted_processing_time_min`) so predicted durations remain physically positive.
- **Downstream Consumer**: Candidate replacement/refinement for analytical time estimates in adaptive scheduling (Phase 10+).

### 2.2 `cost` (Regression)
- **Wrapper**: `CostPredictor` ([cost_predictor.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/prediction/cost_predictor.py))
- **Inference Post-Processing**: Clamped to `max(0.0, float(pred))` and rounded to 2 decimal places (`predicted_cost_inr`).
- **Why Independent from `processing_time`**: Predicts cost directly from decision-time inputs (hourly rate, complexity, batch/quantity, setup time, machine workload) rather than chaining another model's predicted processing time error.

### 2.3 `energy_kwh` (Regression)
- **Wrapper**: `EnergyPredictor` ([energy_predictor.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/prediction/energy_predictor.py))
- **Inference Post-Processing**: Clamped to `max(0.0, float(pred))` and rounded to 4 decimal places (`predicted_energy_kwh`).
- **Role in Sustainability**: Enables energy-aware dispatching comparisons across machines with differing `machine_power_kw` and `machine_speed_factor`.

### 2.4 `quality_label` (Binary Classification)
- **Wrapper**: `QualityPredictor` ([quality_predictor.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/prediction/quality_predictor.py))
- **Inference Output**: Returns both hard binary label (`predicted_quality_label` in `{0, 1}`) and continuous defect probability (`quality_risk_probability` in `[0.0, 1.0]`, rounded to 4 decimal places).
- **Important V1 Observation**: In `v1`, defects are rare (`6 / 150` rows = `4.0%`). Therefore probability estimates and ROC-AUC provide stronger risk ranking signals than raw accuracy alone.
