# 19 — Train / Validation / Test Split Strategy

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 3 — Factory Dataset Design  
> **Document Purpose:** Design a leakage-resistant dataset splitting strategy for ML models and rescheduling evaluations, ensuring the test set remains strictly independent.

---

## 1. Why Random Row-Level Splitting Fails in Manufacturing Data

Suppose `observations.csv` has `10,000` rows generated across `500` factory scenarios. If you call a naive `train_test_split(df, test_size=0.2, random_state=42)` at the **row level**:
- Operations from the **same order** (`O042-01`, `O042-02`, `O042-03`) or the **same simulation scenario** (`SC019`) get scattered into both `train` and `test`.
- Those operations share identical order quantities, machine congestion regimes, tool wear trajectories, and scenario seeds.
- As a result, the model partially "memorizes" the scenario context instead of generalizing—inflating test accuracy (**group/scenario data leakage**).

---

## 2. Evaluation of Split Dimensions

| Split Dimension | How It Works | Strengths | Weaknesses | Suitability for AMG-DM |
|---|---|---|---|---|
| **Scenario-Based Split** *(Recommended Primary)* | Entire `scenario_id` groups go exclusively to Train, Validation, or Test (e.g., `GroupKFold` / `GroupShuffleSplit` on `scenario_id`). | Prevents scenario, congestion-regime, and order overlap; directly tests generalization to unseen factory days/scenarios. | Requires generating sufficiently diverse scenarios (`>= 50` in V2, `500+` in V3). | **Primary Strategy (Best)** |
| **Order-Based Split** | Groups all operations of each `order_id` into one split. | Stops within-order leakage (`O001-01`..`05` stay together). | Does not stop scenario-level machine workload / tool-wear leakage if orders share the same scenario run. | **Secondary / Nested Rule** (guaranteed automatically when splitting by `scenario_id`) |
| **Run-Based Split** | Groups by `simulation_id`. | Keeps stochastic simulation trajectories isolated. | If multiple runs share the same underlying scenario/order config, config patterns may still overlap. | **Helpful Complement** alongside scenario grouping |
| **Time-Based Split** | Earlier simulated shifts/dates train; later shifts test. | Mirrors real industrial deployment over time (detects tool wear / concept drift). | Less meaningful when scenarios are independent synthetic snapshots unless multi-day drift is modeled. | **Optional Extension** for multi-shift drift tests |

---

## 3. Recommended Three-Way Split Architecture

AMG-DM adopts a **Scenario-Grouped Three-Way Split** (implemented in Phases 4, 9, and 10; exact percentages/counts finalized after V2/V3 generation):

1. **Training Set (e.g., ~70% of scenarios):**
   - Used to fit ML model weights and hyperparameter cross-validation (`GroupKFold` grouped by `scenario_id`).
   - **Preprocessing Isolation Rule:** Missing-value imputers, numeric scalers (`StandardScaler`), and categorical encoders (`OneHotEncoder` / `OrdinalEncoder`) **must be fitted ONLY on the Training Set**, never on Validation or Test data!
2. **Validation Set (e.g., ~15% of scenarios):**
   - Used to tune hyperparameters (`XGBoost` depth, learning rate), calibrate quality-risk thresholds, and select the best model family in Phase 10.
3. **Held-Out Test Set (e.g., ~15% of scenarios — Strictly Independent):**
   - Locked away until final evaluation in Phase 10 and Phase 15.
   - Ideally generated under **independent operating regimes / seeds** (different order mixes, disruption rates, and tool-wear distributions) to verify that models do not overfit a single generator regime.
   - Never inspected for feature selection or hyperparameter tuning.

### Split Isolation Diagram

```mermaid
flowchart LR
    OBS["observations.csv (All Scenarios)"] --> GRP{"Group Split by scenario_id"}
    GRP --> TR["Training Scenarios (Fit Scalers, Encoders & Models)"]
    GRP --> VA["Validation Scenarios (Tune Hyperparameters & Select Model)"]
    GRP --> TE["Independent Test Scenarios (Final Unbiased Evaluation Only)"]
```

---

## 4. Handling Rare Quality Defects Across Grouped Splits

Because `quality_label = 1` (defective) is an imbalanced minority class, naive group splitting could accidentally leave very few defects in Validation or Test. In Phase 4/9, AMG-DM will use **stratified group splitting** (`StratifiedGroupKFold` on `y=quality_label, groups=scenario_id`) to guarantee both:
1. **Zero `scenario_id` overlap** between Train, Validation, and Test.
2. **Balanced defect proportions** across every split.
