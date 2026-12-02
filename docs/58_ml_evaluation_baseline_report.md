# Phase 9 — ML Baseline Evaluation Report (`v1`, `seed=42`)

> [!IMPORTANT]
> All metrics below were measured on the **synthetic V1 dataset** (`150` observations across `10` simulation scenarios) using **stratified scenario-grouped splitting**. In Phase 9, we compare baseline models transparently without tuning hyperparameters or selecting a final winner (reserved for Phase 10).

---

## 1. Split Summary (`stratified_scenario_grouped_split`)

| Split | Scenarios | Row Count | Defect Count (`quality_label == 1`) |
| :--- | :--- | :---: | :---: |
| **Train** | `SC001, SC003, SC005, SC006, SC009, SC010` | 90 | 3 |
| **Validation** | `SC004, SC008` | 30 | 0 |
| **Test** | `SC002, SC007` | 30 | 3 |

---

## 2. Regression Targets (MAE, RMSE, $R^2$)

### 2.1 `processing_time` (minutes)

| Model | Split | MAE | RMSE | $R^2$ |
| :--- | :--- | :---: | :---: | :---: |
| `linear_regression` | Train | 3.014 | 4.1446 | 0.9528 |
| `linear_regression` | Validation | 4.2912 | 5.6038 | 0.9064 |
| `linear_regression` | **Test** | **3.4767** | **4.5917** | **0.935** |
| `random_forest` | Train | 1.9494 | 2.9094 | 0.9768 |
| `random_forest` | Validation | 5.4758 | 7.1711 | 0.8467 |
| `random_forest` | **Test** | **3.9711** | **5.2223** | **0.9159** |

### 2.2 `cost` (INR)

| Model | Split | MAE | RMSE | $R^2$ |
| :--- | :--- | :---: | :---: | :---: |
| `linear_regression` | Train | 21.6738 | 30.9124 | 0.9592 |
| `linear_regression` | Validation | 36.0187 | 46.2195 | 0.9203 |
| `linear_regression` | **Test** | **21.6877** | **30.123** | **0.9501** |
| `random_forest` | Train | 19.0587 | 28.2807 | 0.9658 |
| `random_forest` | Validation | 50.8157 | 66.6217 | 0.8344 |
| `random_forest` | **Test** | **26.0742** | **35.2297** | **0.9317** |

### 2.3 `energy_kwh` (kWh)

| Model | Split | MAE | RMSE | $R^2$ |
| :--- | :--- | :---: | :---: | :---: |
| `linear_regression` | Train | 0.3354 | 0.4713 | 0.9364 |
| `linear_regression` | Validation | 0.7093 | 0.8866 | 0.8221 |
| `linear_regression` | **Test** | **0.3022** | **0.4127** | **0.9341** |
| `random_forest` | Train | 0.2655 | 0.4193 | 0.9497 |
| `random_forest` | Validation | 0.8141 | 1.0589 | 0.7462 |
| `random_forest` | **Test** | **0.3406** | **0.4588** | **0.9186** |

**Regression Observation**: On all three continuous targets, `linear_regression` outperforms `random_forest` on held-out Test scenarios (`R²` `0.935` vs `0.9159` on time; `0.9501` vs `0.9317` on cost; `0.9341` vs `0.9186` on energy). Two factors explain this: (1) synthetic physics equations in Phase 4 combine near-linear additive terms (setup time, speed-adjusted processing, rate $\times$ time), and (2) with only 90 training rows, tree ensembles experience higher variance across unseen scenarios.

---

## 3. Classification Target: `quality_label` (0 = Acceptable, 1 = Defect)

| Model | Split | Accuracy | Precision | Recall | F1 | ROC-AUC | Confusion Matrix (`tn/fp/fn/tp`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `logistic_regression` | Train | 0.8556 | 0.1875 | 1.0 | 0.3158 | 0.9808 | `74 / 13 / 0 / 3` |
| `logistic_regression` | Validation | 0.9667 | 0.0 | 0.0 | 0.0 | `null` | `29 / 1 / 0 / 0` |
| `logistic_regression` | **Test** | **0.9** | **0.0** | **0.0** | **0.0** | **0.7531** | `27 / 0 / 3 / 0` |
| `random_forest` | Train | 0.9889 | 0.75 | 1.0 | 0.8571 | 1.0 | `86 / 1 / 0 / 3` |
| `random_forest` | Validation | 1.0 | 0.0 | 0.0 | 0.0 | `null` | `30 / 0 / 0 / 0` |
| `random_forest` | **Test** | **0.9** | **0.0** | **0.0** | **0.0** | **0.3951** | `27 / 0 / 3 / 0` |

### Critical Honest Finding on `quality_label`
- **Misleading Accuracy**: Both models achieve `0.9` Test accuracy solely by predicting `0` ("Acceptable") on all 30 test rows (`tn=27, fp=0, fn=3, tp=0`).
- **Root Cause**: V1 contains only **6 defective rows in total** across 150 observations (3 in Train, 0 in Validation — making Validation ROC-AUC undefined `null` — and 3 in Test). Three positive training samples are far too few to learn a reliable decision boundary across 36 encoded features.
- **Signal Comparison**: `logistic_regression` retains useful risk-ranking probability separation on Test (`ROC-AUC = 0.7531`), whereas `random_forest` severely overfits the 3 positive training examples (`Train ROC-AUC = 1.0` -> `Test ROC-AUC = 0.3951`). Addressing this class imbalance (e.g., generating a larger V2 dataset, threshold calibration, or cost-sensitive modeling) is cleanly scoped for **Phase 10**.
