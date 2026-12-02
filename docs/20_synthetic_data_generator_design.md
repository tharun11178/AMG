# 20 — Synthetic Data Generator Design

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 4 — Synthetic Dataset Generator  
> **Document Purpose:** Document the modular Python architecture, configuration design, scaling presets, and reproducibility mechanism of `src/data_generation/`.

---

## 1. Architecture Overview

The Phase 4 synthetic dataset generator is implemented as a modular, pure-Python package under `src/data_generation/`. Using Python's standard library (`random.Random`, `math`, `csv`, `json`, `collections`, `dataclasses`) keeps dataset generation portable, deterministic, and independent of compiled external runtime dependencies.

### Module Breakdown

| Module | File | Responsibility |
|---|---|---|
| **Configuration** | [`config.py`](../src/data_generation/config.py) | `GeneratorConfig` dataclass and `get_preset_config()` presets (`v1`, `v2`, `v3`). |
| **Machine Generator** | [`machines.py`](../src/data_generation/machines.py) | Generates `machines.csv` (`M01`–`M04` baseline + scaled V2/V3 machines). |
| **Material Generator** | [`materials.py`](../src/data_generation/materials.py) | Generates `materials.csv` (`MAT001`–`MAT007`). |
| **Process Generator** | [`processes.py`](../src/data_generation/processes.py) | Generates `processes.csv` (`PRC001`–`PRC006`). |
| **Tool Generator** | [`tools.py`](../src/data_generation/tools.py) | Generates `tools.csv` (`T001`–`T008`) with seeded `condition_score` and `remaining_life`. |
| **Product Generator** | [`products.py`](../src/data_generation/products.py) | Generates `products.csv` (`PRD001`–`PRD005` + scaled V2/V3 components). |
| **Master Coordinator** | [`master_data.py`](../src/data_generation/master_data.py) | Orchestrates all 5 master tables via `generate_master_data()`. |
| **Order Generator** | [`orders.py`](../src/data_generation/orders.py) | Generates `orders.csv` (`O001`–`O005` baseline + scaled orders). |
| **Operation Generator** | [`operations.py`](../src/data_generation/operations.py) | Decomposes orders into `4–8` operations (`operations.csv`) linked to processes and tools. |
| **Precedence Generator** | [`precedence.py`](../src/data_generation/precedence.py) | Generates acyclic DAG precedence edges (`operation_precedence.csv`), supporting linear and parallel branching routes. |
| **Compatibility Generator** | [`compatibility.py`](../src/data_generation/compatibility.py) | Generates `operation_machine_compatibility.csv` from `PROCESS_MACHINE_CAPABILITIES`. |
| **Observation Generator** | [`observations.py`](../src/data_generation/observations.py) | Generates `observations.csv` with non-linear multi-factor targets (`processing_time`, `cost`, `energy_kwh`, `quality_label`). |
| **Event Generator** | [`events.py`](../src/data_generation/events.py) | Generates `machine_events.csv` prioritizing `BREAKDOWN` disruptions. |
| **Validator** | [`validation.py`](../src/data_generation/validation.py) | Runs 8 automated checks against Phase 3 JSON Schemas and manufacturing rules. |
| **CSV Exporter** | [`export.py`](../src/data_generation/export.py) | Exports schema-ordered CSVs, `dataset_manifest.json`, and `validation_report.json`. |
| **Orchestrator & CLI** | [`generator.py`](../src/data_generation/generator.py) | Runs end-to-end generation (`generate_all_datasets`, `run_generation_pipeline`, CLI). |

---

## 2. Configurable Scaling Presets

`GeneratorConfig` supports clean scaling across all three Phase 3 dataset tiers:

| Parameter | V1 (`v1`) | V2 (`v2`) | V3 (`v3`) |
|---|---:|---:|---:|
| `num_machines` | `4` | `10` | `18` |
| `num_products` | `5` | `8` | `15` |
| `num_orders` | `5` | `100` | `800` |
| `min_operations_per_order` | `4` | `4` | `4` |
| `max_operations_per_order` | `8` | `8` | `8` |
| `num_observations` | `150` | `5,000` | `30,000` |
| `num_disruption_events` | `15` | `180` | `600` |
| `num_scenarios` | `10` | `100` | `500` |
| `allow_branching_precedence` | `False` | `True` | `True` |

---

## 3. Reproducibility Mechanism

1. `generate_all_datasets(config)` instantiates an isolated `random.Random(config.random_seed)` instance—never touching Python's global RNG state.
2. Every stochastic draw (machine parameters, tool conditions, setup times, compatibility jitter, observation regimes, noise, and disruption events) consumes that single seeded `rng` in deterministic sequence.
3. `export_datasets_to_csv()` writes `dataset_manifest.json` storing `random_seed`, `configuration`, `configuration_hash` (`sha256`), `schema_version`, and `data_provenance="synthetic"`.
4. Running `generate_all_datasets` twice with `random_seed=42` produces **100% identical** records across all 11 tables; changing the seed (e.g., `random_seed=100`) produces distinct observations and events (verified by automated `pytest` tests).
