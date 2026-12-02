# Phase 9 — ML Feature Documentation & Leakage Prevention

## 1. Overview

In manufacturing ML, **feature selection is an engineering boundary, not just an accuracy optimization**. A model deployed inside an adaptive scheduler or Digital Twin must only consume attributes that exist **before** an operation runs on a machine. Including IDs or post-execution measurements creates **data leakage**, causing artificially high offline scores that fail completely on new jobs or unseen factory scenarios.

All approved input features and banned columns are explicitly defined in [ml_config.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/config/ml_config.py) and enforced programmatically by `validate_no_data_leakage()` in [feature_selector.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/preprocessing/feature_selector.py).

---

## 2. Approved Decision-Time Input Features (24 Total)

`load_enriched_observations()` joins `observations` from Phase 5 (`data/processed/v1/`) with pre-execution entity tables (`machines`, `products`, `materials`, `processes`, `tools`, `operations`, `operation_machine_compatibility`).

### 2.1 Numeric Features (`NUMERIC_FEATURES` — 19 features)

| Feature Name | Source Table | Engineering Meaning |
| :--- | :--- | :--- |
| `quantity` | Observations | Number of parts in the manufacturing operation |
| `operation_complexity` | Observations (`complexity`) | Difficulty score of the operation step |
| `setup_time` | Observations | Machine setup time in minutes required before cutting/processing |
| `batch_size` | Observations | Production batch lot size |
| `machine_speed_factor` | Observations | Speed multiplier of the candidate machine |
| `machine_hourly_cost` | Observations | Operating rate of the candidate machine (INR/hr) |
| `machine_power_kw` | Observations | Rated electrical power draw of the candidate machine (kW) |
| `machine_workload` | Observations | Current utilization / workload pressure on the machine |
| `machine_reliability` | Machines (`reliability`) | Historical reliability ratio of the machine |
| `machine_availability` | Machines (`availability`) | Machine availability factor |
| `machine_age` | Machines (`machine_age`) | Machine age in years |
| `product_complexity` | Products (`complexity`) | Overall geometric/tolerance complexity of the product |
| `product_weight_kg` | Products (`weight_kg`) | Mass of the product unit in kilograms |
| `material_hardness` | Observations | Material hardness metric affecting cutting resistance & tool wear |
| `material_density` | Materials (`density`) | Density of the raw material |
| `tool_condition` | Observations | Current tool wear health score observed pre-run |
| `tool_remaining_life` | Tools (`remaining_life`) | Estimated remaining useful life of the required tool |
| `compatibility_score` | Operation-Machine Compat | Phase 6/7 compatibility fitness score (default `0.85` if absent) |
| `capability_level` | Operation-Machine Compat | Discrete capability match tier (default `2` if absent) |

### 2.2 Categorical Features (`CATEGORICAL_FEATURES` — 5 features)

| Feature Name | Source Table | Engineering Meaning |
| :--- | :--- | :--- |
| `process_id` | Observations | Manufacturing process type identifier (`PRC001`–`PRC005`) |
| `process_category` | Processes | High-level process family (e.g., machining, assembly, finishing) |
| `machine_type` | Observations | Machine functional category |
| `material_type` | Materials | Material class (e.g., aluminum, steel, alloy) |
| `shift` | Observations | Factory operating shift |

---

## 3. Strictly Forbidden Columns (Leakage Safeguards)

Two classes of columns are strictly forbidden from entering `X` via `DataLeakageError`:

1. **`FORBIDDEN_IDENTIFIER_COLUMNS`** (9 columns):
   - `observation_id`, `operation_id`, `order_id`, `scenario_id`, `schedule_id`, `required_tool_id`, `machine_id`, `product_id`, `material_id`
   - *Why forbidden*: Including IDs lets models memorize individual simulated orders, entities, or scenario keys instead of learning generalizable physics/process rules (speed, power, hardness, tool wear). Note that `scenario_id` and `observation_id` are retained temporarily **only** to execute `split_by_scenario()` and verify split isolation before `select_features_and_target()` strips them.
2. **`FORBIDDEN_TARGET_COLUMNS`** (4 columns):
   - `processing_time`, `cost`, `energy_kwh`, `quality_label`
   - *Why forbidden*: All four are **post-execution outcomes** realized simultaneously after machining completes. Using `processing_time` to predict `cost` or `energy_kwh` would leak future execution information unavailable at scheduling time!

---

## 4. Preprocessing Transformations (Zero Train/Test Leakage)

Handled by `PreprocessingPipeline` in [preprocessing_pipeline.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/preprocessing/preprocessing_pipeline.py):
- **Numeric columns (`NumericTransformer`)**: Learns training-set medians (for `None`/`NaN` imputation) and training-set mean & standard deviation (with zero-variance guard) for z-score standardization.
- **Categorical columns (`CategoricalOneHotEncoder`)**: Learns sorted category vocabularies strictly from training rows and encodes as `col=value` binary columns (`0.0`/`1.0`). Unseen or `None` categories at validation/test/inference time encode cleanly as all-zeros without crashing.
- Calling `.transform()` before `.fit()` raises a `RuntimeError`.
