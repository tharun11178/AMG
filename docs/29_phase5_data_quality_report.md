# 29 — Phase 5 Data Quality Report (`v1`)

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 5 — Data Cleaning & Validation  
> **Document Purpose:** Summarize observed profiling, validation, anomaly, cleaning, and `pytest` results for the `v1` dataset.

---

## 1. Pipeline Execution Summary

- **Command Executed:** `python -m src.data_validation.pipeline --version v1`
- **Source Directory:** `data/synthetic/v1/` (preserved completely unmodified)
- **Cleaned Output Directory:** `data/processed/v1/`
- **Reports Directory:** `data/reports/`
- **Final Revalidation Passed:** **`True`**

---

## 2. Profiling & Cleaned Row Counts

| Dataset | Rows | Columns | Complete Row Duplicates | Missing Cells |
|---|---:|---:|---:|---:|
| `machines` | `4` | `10` | `0` | `0` |
| `materials` | `7` | `7` | `0` | `0` |
| `processes` | `6` | `4` | `0` | `0` |
| `tools` | `8` | `6` | `0` | `0` |
| `products` | `5` | `6` | `0` | `0` |
| `orders` | `5` | `7` | `0` | `0` |
| `operations` | `25` | `9` | `0` | `0` |
| `operation_precedence` | `20` | `2` | `0` | `0` |
| `operation_machine_compatibility` | `100` | `5` | `0` | `0` |
| `observations` | `150` | `23` | `0` | `0` |
| `machine_events` | `15` | `8` | `0` | `1` *(Legitimate Null)* |

---

## 3. Validation Findings Across Checks

| Check Stage | Result | Key Details |
|---|---|---|
| **Missing Values** | `0` Errors | `1` legitimate null (`machine_events` row 5 `MATERIAL_DELAY` has empty `machine_id`, as designed). |
| **Duplicates** | `0` Issues | Zero duplicate PKs, full rows, semantic observations, or `(order_id, sequence_number)` pairs. |
| **Type Validation** | `0` Errors | All 11 CSVs parsed cleanly into schema types with `0` format errors. |
| **Range Validation** | `0` Violations | All quantities, times, costs, energy, scales, and compatibility scores valid. |
| **Referential Integrity** | `0` Invalid FKs | 100% foreign-key match across all master, transactional, observation, and event tables. |
| **Manufacturing Logic** | `0` Issues | All 5 orders have valid contiguous sequences (`4–6` ops), DAG precedence has `0` cycles, all `25/25` ops have compatible machines, and all `150` observations align with parent entities and compatible machines. |
| **Anomaly Detection** | `12` Flagged (`0` Deleted) | `0` `INVALID_DATA`, `0` `SUSPICIOUS_DATA`, `12` `VALID_EXTREME_OBSERVATION` (`1` in `processing_time`, `3` in `cost`, `8` in `energy_kwh` including `4` with $z > 3.0$: `OBS00018`, `OBS00136`, `OBS00144`, `OBS00146`, driven by high complexity `4–5` and elevated workload `0.62–0.94`). |
| **Cleaning Actions** | `0` Modifications | Source V1 data already conformed cleanly; all `150` observations and `15` events preserved intact. |

---

## 4. Automated Test Results (`pytest`)

Command executed: `python -m pytest tests/data_validation tests/data_generation -v`  
Observed result: **`19 passed in 10.03s`** (`10` Phase 5 validation/cleaning tests + `9` Phase 4 generator tests, including intentionally corrupted missing-value, duplicate, type, range, FK, DAG cycle, capability, and anomaly tests).
