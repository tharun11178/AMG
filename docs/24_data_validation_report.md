# 24 — Data Validation & Test Verification Report

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 4 — Synthetic Dataset Generator  
> **Document Purpose:** Record the automated validation checks executed on V1 (`seed=42`), reproducibility verification, and `pytest` unit test outcomes.

---

## 1. Automated Validation Summary (`validation_report.json`)

- **Overall Result:** `is_valid = true`
- **Checks Executed (`8/8` Passed):**
  1. `json_schema_conformance` — Verified all 11 datasets against `data/schemas/*.json` (required columns, no unexpected columns, types, regex patterns, enums, min/max bounds).
  2. `unique_primary_keys` — Verified zero duplicate primary keys (including composite PKs on `operation_precedence` and `operation_machine_compatibility`).
  3. `referential_integrity` — Verified 100% foreign key integrity across `material_id`, `compatible_process`, `product_id`, `order_id`, `process_id`, `required_tool_id`, `operation_id`, and `machine_id`.
  4. `manufacturing_time_quantity_and_routing` — Verified `due_time >= release_time`, `quantity > 0`, `4–8` operations per order, and unique `sequence_number` per order.
  5. `precedence_dag_acyclicity` — Verified zero self-loops and zero cycles via Kahn's topological sort algorithm.
  6. `fjsp_machine_compatibility` — Verified every operation (`25/25`) has at least one compatible machine and all compatible pairs strictly obey `PROCESS_MACHINE_CAPABILITIES`.
  7. `observations_targets_and_distributions` — Verified `processing_time > 0`, `cost >= 0`, `energy_kwh >= 0`, and non-degenerate `quality_label` balance (`4.0%` defect rate).
  8. `machine_events_logic` — Verified non-`MATERIAL_DELAY` events reference a valid `machine_id` with valid timestamps and durations.
- **Errors:** `0`
- **Warnings:** `0`

---

## 2. Pytest Suite Results (`tests/data_generation/`)

Command executed: `python -m pytest tests/data_generation -v`  
Observed result: **`9 passed in 0.67s`**

| Test File | Test Case | Status | What It Verified |
|---|---|---|---|
| `test_generator.py` | `test_v1_generation_counts_and_validation` | `PASSED` | V1 counts, 11 CSV exports, manifest provenance, and schema-ordered CSV rows. |
| `test_generator.py` | `test_reproducibility_same_seed_and_different_seed` | `PASSED` | `seed=42` == `seed=42` identically; `seed=42` != `seed=100` in observations/events. |
| `test_generator.py` | `test_scaled_config_with_branching_precedence` | `PASSED` | Scaled mini-V2 (`8` machines, `12` orders) with branching DAG precedence passes validation. |
| `test_validation.py` | `test_valid_v1_passes_all_checks` | `PASSED` | Valid V1 passes all 8 automated check suites. |
| `test_validation.py` | `test_detects_precedence_cycle` | `PASSED` | Injecting a cycle (`O001-05 -> O001-01`) fails validation with cycle error. |
| `test_validation.py` | `test_detects_broken_foreign_key` | `PASSED` | Injecting invalid `product_id="PRD999"` fails referential integrity check. |
| `test_validation.py` | `test_detects_incompatible_machine_assignment` | `PASSED` | Assigning Turning op (`O001-02`) to Drilling machine (`M03`) fails capability check. |
| `test_validation.py` | `test_detects_invalid_due_date_and_negative_target` | `PASSED` | Detects `due_time < release_time` and `processing_time <= 0` in the same validation pass. |
| `test_validation.py` | `test_detects_operation_without_compatible_machine` | `PASSED` | Disabling all compatible machines for `O001-02` fails compatibility coverage check. |

---

## 3. Reproducibility Verification

- Running `generate_all_datasets(get_preset_config("v1", random_seed=42))` twice produces **exact dictionary equality** across all 11 datasets (`data_a == data_b`).
- Running with `random_seed=100` produces distinct `observations` and `machine_events` while maintaining full schema and constraint validity.
