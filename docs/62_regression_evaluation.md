# Phase 10 — Regression Evaluation Report

## 1. Metric Definitions & Statistical Rationale

- **MAE (Mean Absolute Error)**: Average magnitude $|y_i - \hat{y}_i|$ in native units; directly communicates typical scheduling prediction error.
- **RMSE (Root Mean Squared Error)**: $\sqrt{\frac{1}{n}\sum (y_i - \hat{y}_i)^2}$; penalizes large outliers disproportionately—critical because severe schedule underestimation triggers machine queue cascades.
- **$R^2$ Score**: Variance explained compared against predicting a constant target mean.
- **Median AE (MedAE)**: 50th-percentile absolute error; insensitive to extreme edge scenarios.
- **MAPE**: Percentage error $\frac{100}{n}\sum \frac{|y_i - \hat{y}_i|}{|y_i|}$. Safe when target minimums stay far from zero (`processing_time` min `10.17` min, `cost` min `75.81` INR), but requires caution when target operations dip near zero (`energy_kwh` V1 minimum `0.416` kWh, where small errors inflate percentage ratios).

---

## 2. Multi-Split & Baseline Comparison Tables (`v1`, `seed=42`)

### 2.1 `processing_time` (minutes)

| Model / Baseline | Train MAE | Val MAE | Test MAE | Test RMSE | Train $R^2$ | Val $R^2$ | Test $R^2$ | Test MedAE | Test MAPE (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `mean_baseline` | 16.2415 | 14.786 | 14.9785 | 18.0978 | 0.0 | -0.0225 | -0.0096 | 15.0456 | 52.1847 |
| `median_baseline` | 14.864 | 16.0183 | 13.465 | 19.1485 | -0.1873 | -0.3613 | -0.1302 | 7.94 | 35.7369 |
| `domain_group_baseline` | 5.4418 | 7.5494 | 5.7824 | 8.4233 | 0.8603 | 0.7096 | 0.7813 | 3.1942 | 15.9857 |
| **`linear_regression`** | **3.014** | **4.2912** | **3.4767** | **4.5917** | **0.9528** | **0.9064** | **0.935** | **2.2093** | **10.6958** |
| `random_forest` | 1.9494 | 5.4758 | 3.9711 | 5.2223 | 0.9768 | 0.8467 | 0.9159 | 2.8479 | 11.6411 |

- **Baseline Gain (`linear_regression`)**: `-76.79%` Test MAE vs `mean_baseline`; **`-39.87%` Test MAE** (`-45.49%` Test RMSE) vs `domain_group_baseline`.

### 2.2 `cost` (INR)

| Model / Baseline | Train MAE | Val MAE | Test MAE | Test RMSE | Train $R^2$ | Val $R^2$ | Test $R^2$ | Test MedAE | Test MAPE (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `mean_baseline` | 124.0931 | 137.8244 | 110.5349 | 135.7149 | 0.0 | -0.0657 | -0.0135 | 94.0991 | 43.1562 |
| `median_baseline` | 114.3182 | 145.3953 | 86.8403 | 141.3604 | -0.1447 | -0.3745 | -0.0996 | 46.6 | 26.1612 |
| `domain_group_baseline` | 42.7419 | 61.8888 | 46.6479 | 60.0262 | 0.8716 | 0.7516 | 0.8017 | 32.5849 | 18.0752 |
| **`linear_regression`** | **21.6738** | **36.0187** | **21.6877** | **30.123** | **0.9592** | **0.9203** | **0.9501** | **14.6266** | **8.1162** |
| `random_forest` | 19.0587 | 50.8157 | 26.0742 | 35.2297 | 0.9658 | 0.8344 | 0.9317 | 14.7872 | 10.0327 |

- **Baseline Gain (`linear_regression`)**: `-80.38%` Test MAE vs `mean_baseline`; **`-53.51%` Test MAE** (`-49.82%` Test RMSE) vs `domain_group_baseline`.

### 2.3 `energy_kwh` (kWh)

| Model / Baseline | Train MAE | Val MAE | Test MAE | Test RMSE | Train $R^2$ | Val $R^2$ | Test $R^2$ | Test MedAE | Test MAPE (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `mean_baseline` | 1.4212 | 1.6585 | 1.2769 | 1.6174 | 0.0 | -0.0671 | -0.0118 | 0.9928 | 56.8104 |
| `median_baseline` | 1.3154 | 1.7219 | 1.0597 | 1.6663 | -0.1071 | -0.3026 | -0.0739 | 0.6315 | 36.8444 |
| `domain_group_baseline` | 0.5623 | 0.9984 | 0.5222 | 0.6983 | 0.8314 | 0.5937 | 0.8114 | 0.3234 | 20.217 |
| **`linear_regression`** | **0.3354** | **0.7093** | **0.3022** | **0.4127** | **0.9364** | **0.8221** | **0.9341** | **0.2325** | **12.5354** |
| `random_forest` | 0.2655 | 0.8141 | 0.3406 | 0.4588 | 0.9497 | 0.7462 | 0.9186 | 0.2305 | 13.7233 |

- **Baseline Gain (`linear_regression`)**: `-76.33%` Test MAE vs `mean_baseline`; **`-42.13%` Test MAE** (`-40.90%` Test RMSE) vs `domain_group_baseline`.
- Notice that `linear_regression` achieves both higher Test accuracy and substantially lower Validation error than `random_forest` on all three regression targets.
