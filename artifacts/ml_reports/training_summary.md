# AMG-DM Phase 9 ML Baseline Training Report (`v1`)

- **Total Observations:** `150` (synthetic)
- **Split Strategy:** `stratified_scenario_grouped_split`
- **Train:** `90` rows (`6` scenarios, `3` defects)
- **Validation:** `30` rows (`2` scenarios, `0` defects)
- **Test:** `30` rows (`2` scenarios, `3` defects)

## Regression Targets (Test Split)

| Target | Model | Test MAE | Test RMSE | Test R² |
|---|---|---:|---:|---:|
| `processing_time` | `linear_regression` | 3.4767 | 4.5917 | 0.935 |
| `processing_time` | `random_forest` | 3.9711 | 5.2223 | 0.9159 |
| `cost` | `linear_regression` | 21.6877 | 30.123 | 0.9501 |
| `cost` | `random_forest` | 26.0742 | 35.2297 | 0.9317 |
| `energy_kwh` | `linear_regression` | 0.3022 | 0.4127 | 0.9341 |
| `energy_kwh` | `random_forest` | 0.3406 | 0.4588 | 0.9186 |

## Classification Target (`quality_label`, Test Split)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Confusion (TN/FP/FN/TP) |
|---|---:|---:|---:|---:|---:|---|
| `logistic_regression` | 0.9 | 0.0 | 0.0 | 0.0 | 0.7531 | 27/0/3/0 |
| `random_forest` | 0.9 | 0.0 | 0.0 | 0.0 | 0.3951 | 27/0/3/0 |
