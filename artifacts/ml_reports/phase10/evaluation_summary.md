# AMG-DM Phase 10 Model Evaluation & Selection Summary

- **Dataset Version:** `v1` (`synthetic`, 150 rows)
- **Split Strategy:** `stratified_scenario_grouped_split`
- **Train / Val / Test:** 90 / 30 / 30
- **Evaluation Date (UTC):** `2026-12-01T15:06:35.076417+00:00`

## Selected Models Summary

| Target | Status | Selected Model | Decision |
| :--- | :--- | :--- | :--- |
| `processing_time` | `selected` | `linear_regression` | Selected 'linear_regression' for 'processing_time'. |
| `cost` | `selected` | `linear_regression` | Selected 'linear_regression' for 'cost'. |
| `energy_kwh` | `selected` | `linear_regression` | Selected 'linear_regression' for 'energy_kwh'. |
| `quality_label` | `no_reliable_model_selected` | `None` | No reliable model selected for this prediction task. |

## Regression Test Comparison (vs Domain & Mean Baselines)

| Target | Candidate / Baseline | Test MAE | Test RMSE | Test R2 | Test MedAE | Test MAPE (%) | CV Mean R2 (+/- std) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `processing_time` | `mean_baseline` | 14.9785 | 18.0978 | -0.0096 | 15.0456 | 52.1847 | -0.0316 (+/- 0.0237) |
| `processing_time` | `median_baseline` | 13.465 | 19.1485 | -0.1302 | 7.94 | 35.7369 | -0.1798 (+/- 0.1227) |
| `processing_time` | `domain_group_baseline` | 5.7824 | 8.4233 | 0.7813 | 3.1942 | 15.9857 | 0.8071 (+/- 0.0588) |
| `processing_time` | `linear_regression` | 3.4767 | 4.5917 | 0.935 | 2.2093 | 10.6958 | 0.9172 (+/- 0.0162) |
| `processing_time` | `random_forest` | 3.9711 | 5.2223 | 0.9159 | 2.8479 | 11.6411 | 0.908 (+/- 0.0056) |
| `cost` | `mean_baseline` | 110.5349 | 135.7149 | -0.0135 | 94.0991 | 43.1562 | -0.0353 (+/- 0.052) |
| `cost` | `median_baseline` | 86.8403 | 141.3604 | -0.0996 | 46.6 | 26.1612 | -0.1614 (+/- 0.1072) |
| `cost` | `domain_group_baseline` | 46.6479 | 60.0262 | 0.8017 | 32.5849 | 18.0752 | 0.8099 (+/- 0.0516) |
| `cost` | `linear_regression` | 21.6877 | 30.123 | 0.9501 | 14.6266 | 8.1162 | 0.9261 (+/- 0.0222) |
| `cost` | `random_forest` | 26.0742 | 35.2297 | 0.9317 | 14.7872 | 10.0327 | 0.8444 (+/- 0.0771) |
| `energy_kwh` | `mean_baseline` | 1.2769 | 1.6174 | -0.0118 | 0.9928 | 56.8104 | -0.0451 (+/- 0.0647) |
| `energy_kwh` | `median_baseline` | 1.0597 | 1.6663 | -0.0739 | 0.6315 | 36.8444 | -0.1217 (+/- 0.1037) |
| `energy_kwh` | `domain_group_baseline` | 0.5222 | 0.6983 | 0.8114 | 0.3234 | 20.217 | 0.7224 (+/- 0.1088) |
| `energy_kwh` | `linear_regression` | 0.3022 | 0.4127 | 0.9341 | 0.2325 | 12.5354 | 0.8615 (+/- 0.0434) |
| `energy_kwh` | `random_forest` | 0.3406 | 0.4588 | 0.9186 | 0.2305 | 13.7233 | 0.8247 (+/- 0.0654) |

## Quality Classification Comparison

| Candidate / Baseline | Test Acc | Test Prec | Test Rec | Test F1 | Test ROC-AUC | Test PR-AUC | CM (`tn/fp/fn/tp`) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `majority_baseline` | 0.9 | 0.0 | 0.0 | 0.0 | 0.2099 | 0.0822 | `27/0/3/0` |
| `logistic_regression` | 0.9 | 0.0 | 0.0 | 0.0 | 0.7531 | 0.5167 | `27/0/3/0` |
| `random_forest` | 0.9 | 0.0 | 0.0 | 0.0 | 0.3951 | 0.3947 | `27/0/3/0` |
