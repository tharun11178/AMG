# 25 — Data Cleaning & Validation Pipeline Architecture

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 5 — Data Cleaning & Validation  
> **Document Purpose:** Document the modular 13-stage validation and cleaning pipeline implemented under `src/data_validation/`.

---

## 1. Pipeline Workflow

```mermaid
flowchart TD
    A["1. Load Raw CSVs (loader.py)"] --> B["2. Profile Datasets (profiling.py)"]
    B --> C["3. Detect Missing Values (missing_values.py)"]
    C --> D["4. Detect Duplicates (duplicate_detection.py)"]
    D --> E["5. Validate & Parse Types (type_validation.py)"]
    E --> F["6. Validate Ranges (range_validation.py)"]
    F --> G["7. Validate Foreign Keys (referential_integrity.py)"]
    G --> H["8. Validate Manufacturing Logic (manufacturing_validation.py)"]
    H --> I["9. Flag Statistical & Domain Anomalies (anomaly_detection.py)"]
    I --> J["10. Apply Audited Cleaning Rules (cleaning.py)"]
    J --> K["11. Revalidate Cleaned Data"]
    K -->|"Passed"| L["12. Export Clean CSVs -> data/processed/v1/"]
    K -->|"Failed (strict=True)"| M["Halt & Raise PipelineValidationError"]
    L --> N["13. Write JSON & Markdown Reports -> data/reports/"]
    M --> N
```

---

## 2. Module Breakdown (`src/data_validation/`)

| Module | File | Responsibility |
|---|---|---|
| **Loader** | [`loader.py`](../src/data_validation/loader.py) | Loads all 11 core CSVs (and optional schedule/simulation CSVs if present), checks required headers against `data/schemas/*.json`, and preserves original files untouched. |
| **Profiling** | [`profiling.py`](../src/data_validation/profiling.py) | Computes row/column counts, missing counts, unique counts, duplicate rows, min/max/mean/median/std_dev, and categorical value counts. |
| **Missing Values** | [`missing_values.py`](../src/data_validation/missing_values.py) | Classifies missing cells into `REQUIRED_MISSING_ERROR`, `LEGITIMATE_NULL`, or `OPTIONAL_MISSING_RECOVERABLE`. |
| **Duplicates** | [`duplicate_detection.py`](../src/data_validation/duplicate_detection.py) | Detects duplicate primary keys, complete duplicate rows, duplicate semantic observations, and duplicate `(order_id, sequence_number)` links. |
| **Type Validation** | [`type_validation.py`](../src/data_validation/type_validation.py) | Parses CSV text into strict Python types (`int`, `float`, `bool`, `str`, `None`), validates enums and regex patterns, and logs normalizations. |
| **Range Validation** | [`range_validation.py`](../src/data_validation/range_validation.py) | Enforces Phase 3 JSON Schema bounds and cross-column rules (`due_time >= release_time`, `processing_time > 0`, compatibility score consistency). |
| **Referential Integrity** | [`referential_integrity.py`](../src/data_validation/referential_integrity.py) | Verifies all foreign keys across master, transactional, observation, event, and optional schedule tables. |
| **Manufacturing Logic** | [`manufacturing_validation.py`](../src/data_validation/manufacturing_validation.py) | Checks order operation coverage, sequence continuity, DAG acyclicity (Kahn's sort / NetworkX if available), FJSP capability alignment, and observation consistency. |
| **Anomaly Detection** | [`anomaly_detection.py`](../src/data_validation/anomaly_detection.py) | Flags IQR, Z-score, and domain anomalies into `INVALID_DATA`, `SUSPICIOUS_DATA`, or `VALID_EXTREME_OBSERVATION` without deleting rows. |
| **Cleaning** | [`cleaning.py`](../src/data_validation/cleaning.py) | Applies only justified, non-destructive cleaning edits and writes an explicit audit log of every change. |
| **Reporting** | [`reporting.py`](../src/data_validation/reporting.py) | Writes 8 JSON reports plus `quality_summary.md` to `data/reports/`. |
| **Pipeline Orchestrator** | [`pipeline.py`](../src/data_validation/pipeline.py) | Executes stages 1–13 (`PipelineConfig`, `run_validation_and_cleaning_pipeline`, CLI). |

---

## 3. Running the Pipeline

```powershell
python -m src.data_validation.pipeline --version v1
```

- **Source Preservation:** Never modifies `data/synthetic/v1/`.
- **Clean Output:** Writes validated CSVs to `data/processed/v1/`.
- **Quality Reports:** Writes machine-readable JSON reports and `quality_summary.md` to `data/reports/`.
