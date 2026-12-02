# Phase 10 — Classification Evaluation Report (`quality_label`)

## 1. Class Imbalance in V1

Quality outcome (`quality_label`: `0` = Acceptable, `1` = Quality defect) exhibits **extreme positive scarcity** in V1 (`150` rows total, **6 defects = 4.0% positive rate**):
- **Train (`90` rows)**: `3` positives (`3.33%`), `87` negatives (`SC001: 2, SC009: 1`)
- **Validation (`30` rows)**: `0` positives (`0.0%`), `30` negatives (ROC-AUC and PR-AUC mathematically undefined `null`)
- **Test (`30` rows)**: `3` positives (`10.0%`), `27` negatives (`SC007: 3`)

---

## 2. Full Multi-Split Classification Comparison

| Model / Baseline | Split | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Confusion Matrix (`tn/fp/fn/tp`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `majority_baseline` | Train | 0.9667 | 0.0 | 0.0 | 0.0 | — | — | `87 / 0 / 3 / 0` |
| `majority_baseline` | Val | 1.0 | 0.0 | 0.0 | 0.0 | `null` | `null` | `30 / 0 / 0 / 0` |
| `majority_baseline` | **Test** | **0.9** | **0.0** | **0.0** | **0.0** | — | — | `27 / 0 / 3 / 0` |
| `logistic_regression` | Train | 0.8556 | 0.1875 | 1.0 | 0.3158 | 0.9808 | 0.5556 | `74 / 13 / 0 / 3` |
| `logistic_regression` | Val | 0.9667 | 0.0 | 0.0 | 0.0 | `null` | `null` | `29 / 1 / 0 / 0` |
| `logistic_regression` | **Test** | **0.9** | **0.0** | **0.0** | **0.0** | **0.7531** | **0.5167** | `27 / 0 / 3 / 0` |
| `random_forest` | Train | 0.9889 | 0.75 | 1.0 | 0.8571 | 1.0 | 1.0 | `86 / 1 / 0 / 3` |
| `random_forest` | Val | 1.0 | 0.0 | 0.0 | 0.0 | `null` | `null` | `30 / 0 / 0 / 0` |
| `random_forest` | **Test** | **0.9** | **0.0** | **0.0** | **0.0** | **0.3951** | **0.3947** | `27 / 0 / 3 / 0` |

*(Note: `majority_baseline` Test probability ordering ties at constant `pos_rate`, so its rank-based curve points reflect row-order artifacts rather than learned discrimination.)*

---

## 3. Why Accuracy Alone Is Misleading & Error Consequences

1. **The Accuracy Paradox**: A trivial classifier that predicts `0` ("Acceptable") blindly achieves `90.0%` Test Accuracy (`27 / 30`) while catching **zero** defective operations (`TP = 0, FN = 3`).
2. **Unequal Cost of Classification Errors in Manufacturing**:
   - **False Negative (`FN = 3` on Test)**: A defective part passes unflagged, leading to scrap, assembly rework, delayed customer orders, or safety/warranty failures.
   - **False Positive (`FP`)**: An acceptable operation is flagged conservatively, incurring minor secondary inspection time or routing to an alternate machine. In quality assurance, **high Recall** (catching defects) cannot be sacrificed for naive accuracy.
3. **Diagnostic Contrast**: `logistic_regression` learned genuine risk-ranking probabilities (`Test ROC-AUC = 0.7531`, `PR-AUC = 0.5167`) even though its predicted probabilities for the unseen scenario remained below the fixed `0.5` cutoff. In contrast, `random_forest` memorized the 3 positive training rows (`Train F1 = 0.8571, ROC-AUC = 1.0`) and collapsed completely on unseen Test scenarios (`Test ROC-AUC = 0.3951`).
