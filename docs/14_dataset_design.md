# 14 — Factory Dataset Architecture & Versioning Design

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 3 — Factory Dataset Design  
> **Document Purpose:** Define the 7-category dataset architecture, dataset relationship diagram, cross-phase ID/consistency reconciliation, and dataset versioning strategy for full reproducibility.

> [!NOTE]
> Phase 3 is **dataset design only**. No CSV files, synthetic generators, SQLite databases, or ML models are created in this phase.

---

## 1. Dataset Architecture (7 Categories)

AMG-DM organizes its 15 planned CSV datasets into seven logical categories so static factory knowledge, dynamic events, ML observations, schedules, and experiment benchmarks stay cleanly separated:

| # | Category | Included CSV Datasets | Why This Category Is Required |
|---:|---|---|---|
| **1** | **Master Data** | `machines.csv`, `products.csv`, `processes.csv`, `materials.csv`, `tools.csv` | Defines the stable physical/logical assets and catalog rules of the factory (what exists and what capabilities/costs it has). Changes rarely within a scenario. |
| **2** | **Transactional Data** | `orders.csv`, `operations.csv`, `operation_precedence.csv`, `operation_machine_compatibility.csv` | Captures customer demand and the concrete operation graphs (`4–8` steps/order) plus Flexible Job Shop (`FJSP`) machine eligibility for each order. |
| **3** | **Manufacturing Observation Data** | `observations.csv` | Records simulated/historical execution outcomes (`processing_time`, `cost`, `energy_kwh`, `quality_label`) alongside decision-time conditions—serving as the training/evaluation foundation for ML models. |
| **4** | **Dynamic Event Data** | `machine_events.csv` | Represents time-stamped shop-floor disturbances (`BREAKDOWN`, `REPAIR`, `MAINTENANCE`, `TOOL_FAILURE`, `MATERIAL_DELAY`) that invalidate static schedules and trigger selective rescheduling. |
| **5** | **Schedule Data** | `schedules.csv`, `schedule_operations.csv` | Stores versioned production plans (`baseline`, `ga`, `nsga2`, `selective_repair`, `full_reschedule`) and exact operation-to-machine time placements (`start_time`, `end_time`). |
| **6** | **Simulation Data** | `simulation_runs.csv` | Logs simulation run metadata, explicit `random_seed`, scenario IDs, and data provenance (`synthetic` vs. `benchmark`) so every run is repeatable. |
| **7** | **Experimental Result Data** | `experiment_results.csv` | Records standardized KPIs (`makespan`, `tardiness`, `cost`, `energy`, `utilization`, `schedule_stability`, `recovery_time`, `runtime_seconds`, `feasibility`) for fair scientific comparison. |

---

## 2. Dataset Relationship Diagram

```mermaid
flowchart TB
    subgraph Master["1. Master Data"]
        MAT["materials.csv"] --> PROD["products.csv"]
        PROC["processes.csv"]
        MACH["machines.csv"]
        TOOL["tools.csv"]
    end

    subgraph Transactional["2. Transactional Data"]
        PROD --> ORD["orders.csv"]
        ORD --> OPS["operations.csv"]
        PROC --> OPS
        TOOL --> OPS
        OPS --> PREC["operation_precedence.csv"]
        OPS --> COMP["operation_machine_compatibility.csv"]
        MACH --> COMP
    end

    subgraph Dynamic["3 & 4. Observations & Dynamic Events"]
        OPS --> OBS["observations.csv"]
        MACH --> OBS
        MAT --> OBS
        PROD --> OBS
        MACH --> EVT["machine_events.csv"]
    end

    subgraph SchedulingSim["5 & 6. Schedules & Simulation"]
        OPS --> SCHOP["schedule_operations.csv"]
        MACH --> SCHOP
        SCH["schedules.csv"] --> SCHOP
        SCH --> SIM["simulation_runs.csv"]
        EVT --> SIM
    end

    subgraph Results["7. Experimental Results"]
        SIM --> EXP["experiment_results.csv"]
        SCH --> EXP
    end
```

---

## 3. Cross-Phase Consistency Review (Phase 1, Phase 2 & Phase 3)

In accordance with project governance rules, inconsistencies discovered across earlier Phase 1–2 docs and Phase 3 examples are **reported transparently** here rather than silently altered:

| # | Area | Earlier Phase / Prompt Difference | Phase 3 Canonical Design Decision |
|---|---|---|---|
| **1** | **ID Prefix Collisions** | Phase 1 used `P01`–`P06` for **Processes** and `PRD01`–`PRD05` for **Products**. Phase 3 illustrative examples used `P001` for **Products** and `PR001` for **Processes**. Using `P01` and `P001` for two different entities invites join bugs. | Standardize unambiguous prefixes across all schemas: `M01+` (Machines), `PRD001+` (Products), `PRC001+` (Processes), `MAT001+` (Materials), `T001+` (Tools), `O001+` (Orders), `O001-01+` (Operations), `SC001+` (Scenarios), `OBS00001+` (Observations), `E001+` (Events), `SCH001+` (Schedules), `SIM001+` (Simulation Runs), `EXP001+` (Experiments). *(Note: Phase 1's `P01`–`P06` maps 1:1 to `PRC001`–`PRC006`, and `PRD01`–`PRD05` to `PRD001`–`PRD005`.)* |
| **2** | **Material Catalog** | Phase 1 (`02_factory_definition.md`) assigned `Carbon Steel`, `Aluminum Alloy`, `Alloy Steel`, `Mild Steel`, and `Cast Iron` to the 5 products. Phase 3 guidelines suggested initially considering `Aluminum`, `Mild Steel`, `Stainless Steel`, and `Brass`. | `materials.csv` schema supports **all** Phase 1 product materials (`Aluminum`, `Mild Steel`, `Carbon Steel`, `Alloy Steel`, `Cast Iron`) plus `Stainless Steel` and `Brass` for V2/V3 variants. |
| **3** | **Priority Representation** | Phase 1 used text (`High`, `Medium`, `Normal`); Phase 2 stored both `priority_label` and `priority_weight`; Phase 3 uses integer `priority` (`1`–`5`). | Standardize `orders.csv` on integer `priority` (`1=Low`, `2=Normal`, `3=High`, `4=Very High`, `5=Urgent`), cleanly mappable to `priority_label` / `priority_weight`. |
| **4** | **Machine Status & Speed** | Phase 1 omitted `speed_factor`; Phase 2 had `M01` `speed_factor=1.10`, `status=Available`; Phase 3 uses `IDLE`, `speed_factor` (`1.0`, `1.1`, `0.9`, `1.0`), plus `reliability`, `availability`, `machine_age`. | Adopt Phase 3 `machines.csv` columns (`IDLE`/`BUSY`/`DOWN`/`MAINTENANCE`), explicitly labeling `speed_factor`, `reliability`, `availability`, and `machine_age` as **simulated baseline parameters** used by the Phase 4 generator. |
| **5** | **`P01` (Cutting) & `P06` (Inspection) Coverage** | Still open from Phase 1/2 (`A-03`): `M01`–`M04` cover Turning, Milling, Drilling, Grinding, with no dedicated Cutting/Inspection machine yet. | `operation_machine_compatibility.csv` & `machines_schema.json` allow `is_virtual_station` or additional `M05`/`M06` rows without changing schema; owner decision remains flagged. |
| **6** | **Normalized SQLite vs. Flat CSV `observations.csv`** | Phase 2 normalized `Observations` in SQLite (removing static duplicates); Phase 3 specifies flat ML features inside `observations.csv`. | Keep SQLite normalized (`09_database_schema.md`) as the repository store, and treat `observations.csv` as the **denormalized ML dataset view/export** (with strict decision-time vs. target column separation). |
| **7** | **ML Leakage in Proposed Cost/Energy Inputs** | Phase 3 outline listed `processing_time` and `energy` as inputs for Cost Prediction, and `processing_time` as input for Energy Prediction. | Flagged as **decision-time data leakage** in [`16_ml_feature_design.md`](16_ml_feature_design.md): actual `processing_time` and `energy_kwh` are unknown before execution. Models must use pre-execution features (or out-of-fold Stage-1 *predicted* $\hat{t}$, never actual $t$). |

---

## 4. Standardized Units Summary

All 15 datasets strictly adhere to Phase 1 units:
- **Time:** Minutes (`min`) — `release_time`, `due_time`, `setup_time`, `start_time`, `end_time`, `duration`, `processing_time`, `makespan`, `total_tardiness`, `recovery_time` *(note: `runtime_seconds` measures software algorithm compute time in seconds, clearly named `runtime_seconds`)*.
- **Cost:** Indian Rupees (`INR` / `₹`) — `hourly_cost` (`INR/hour`), `unit_cost` (`INR/kg` or `INR/unit`), `cost`, `total_cost`.
- **Energy & Power:** `kWh` (energy) and `kW` (machine power rating).
- **Quantity & Mass:** `units` (order quantity, batch size) and `kg` (product weight, material unit).

---

## 5. Dataset Versioning & Reproducibility Strategy (Task 22)

Every generated dataset release (V1, V2, V3) will include a companion metadata manifest (e.g., `dataset_manifest.json` alongside `data/generated/`) capturing:

| Metadata Field | Example Value | Purpose |
|---|---|---|
| `dataset_version` | `v1.0.0` | Semantic version (`major.minor.patch`) of generated dataset release. |
| `dataset_tier` | `V1_DEBUG` | Identifies scale tier (`V1_DEBUG`, `V2_DEV`, `V3_RESEARCH`). |
| `generator_version` | `gen-0.1.0` | Git commit hash / version of `dataset_generator/`. |
| `schema_version` | `schema-1.0.0` | Version of `data/schemas/*.json` validated against. |
| `random_seed` | `42` | Master RNG seed passed to `numpy.random.default_rng(seed)`. |
| `scenario_ids` | `["SC001", ..., "SC020"]` | Exact list of scenarios included in this dataset bundle. |
| `creation_date` | `2026-11-28T12:00:00Z` | ISO-8601 UTC timestamp of generation. |
| `configuration_hash` | `sha256:abc123...` | Hash of the `config/` YAML/JSON parameters used to generate the data. |
| `source` | `amg_dm_synthetic_generator` | Origin identifier. |
| `data_provenance` | `synthetic` | Explicitly distinguishes `synthetic` data from `benchmark` instances. |

### How Exact Reproduction Works
1. Check out the tagged Git commit (`generator_version` + `schema_version`).
2. Load the archived `config/` snapshot matching `configuration_hash`.
3. Run the Phase 4 generator with the recorded `random_seed` and verify the output passes `data/schemas/*.json` validation.
4. Log the resulting dataset version inside `simulation_runs.csv` and `experiment_results.csv` so every ML model and rescheduling result traces back to an exact dataset snapshot.
