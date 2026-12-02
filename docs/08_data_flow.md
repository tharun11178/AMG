# 08 — End-to-End Data Flow

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 2 — System Architecture & Data Schema  
> **Document Purpose:** Document how data moves from factory configuration through dataset generation, validation, the Manufacturing Genome, ML prediction, scheduling, optimization, simulation, disruption handling, rescheduling, and final dashboard presentation—including failure points and invalid-data handling.

---

## 1. End-to-End Data Flow Diagram

```mermaid
flowchart LR
    CFG["Factory Config (YAML/JSON)"] --> GEN["Dataset Generator"]
    GEN --> RAW["Raw Synthetic Data (CSV/JSON)"]
    RAW --> ING["Data Ingestion"]
    ING --> VAL["Data Validation & Processing"]
    VAL -->|"Valid"| DB[("Processed Data in SQLite")]
    VAL -->|"Invalid"| ERR1["Validation Error Report (Halt)"]

    DB --> GENOME["Manufacturing Genome (NetworkX)"]
    DB --> MLTRAIN["ML Training & Eval"]
    MLTRAIN --> MODELS["Saved ML Models"]

    GENOME --> SCHED["Scheduling Engine"]
    MODELS --> SCHED
    SCHED --> OPT["Optimization Engine (GA / NSGA-II)"]
    OPT --> SVAL1["Schedule Validation"]
    SVAL1 -->|"Feasible"| SIM["Factory Simulation"]
    SVAL1 -->|"Infeasible"| ERR2["Constraint Violation Report"]

    DIS["Disruption Engine"] --> SIM
    SIM -->|"Disruption Triggered"| IMP["Impact Analysis (Genome)"]
    IMP --> RESCH["Selective Rescheduling / Full Baseline"]
    MODELS --> RESCH
    RESCH --> SVAL2["Schedule Validation"]
    SVAL2 -->|"Infeasible"| EXP["Expand Repair Scope / Fallback"]
    EXP --> RESCH
    SVAL2 -->|"Feasible"| SIM

    SIM --> ANL["Results & Analytics"]
    ANL --> DB
    ANL --> VIZ["Visualization (Plotly)"]
    VIZ --> DASH["Dashboard (Streamlit)"]
```

---

## 2. Step-by-Step Data Flow Explanation

| Step | Stage | Producer Module(s) | Consumer Module(s) | Data Artifact / Format | What Happens Here |
|---:|---|---|---|---|---|
| **1** | **Factory Configuration** | Project Owner / `config/` | Dataset Generator | YAML / JSON config files | Defines machines (`M01`–`M04`), processes (`P01`–`P06`), products (`PRD01`–`PRD05`), unit rules, and simulation seed settings. |
| **2** | **Dataset Generation** | `dataset_generator/` (Phase 4) | Data Ingestion | Synthetic CSV/JSON files in `data/generated/` | Generates synthetic orders, routing operations, compatibility scores, tool/material records, and simulated historical observations. |
| **3** | **Raw Data Ingestion** | Data Ingestion (`src/data/`) | Data Validation & Processing | In-memory `pandas.DataFrame`s | Loads raw/generated or benchmark files without modifying values; attaches source metadata. |
| **4** | **Validation & Processing** | Data Validation (`src/data/`) | Manufacturing Data Repository | Validation Report + cleaned tables | Checks types, ranges, units (`min`, `INR`, `kWh`), foreign keys, and DAG acyclicity in precedence. |
| **5** | **Processed Data Storage** | Manufacturing Data Repository | Genome, ML, Scheduler, Simulator | Normalized SQLite tables | Persists validated factory master data and observations as the single source of truth. |
| **6** | **Manufacturing Genome** | Genome Builder (`src/genome/`) | Scheduler, Impact Analysis, Visualization | `NetworkX` MultiDiGraph/DiGraph | Materializes all nodes and typed relationship edges for fast dependency and compatibility traversal. |
| **7** | **Prediction Models** | ML Prediction Engine (`src/prediction/`) | Scheduler, Optimizer, Rescheduler | Trained model artifacts (`models/`) + inference predictions | Trains on historical `Observations` (strictly leak-free) and predicts processing time, cost, energy, and quality risk for candidate `(operation, machine)` pairs. |
| **8** | **Initial Scheduling** | Scheduling Engine (`src/scheduling/`) | Optimization Engine / Validator | Baseline `Schedule` + `Schedule_Operations` | Creates an initial feasible schedule obeying all 12 constraints. |
| **9** | **Optimization** | Optimization Engine (`src/optimization/`) | Schedule Validation | Optimized `Schedule` (GA) or Pareto set (NSGA-II) | Improves schedules against makespan, tardiness, cost, and energy objectives. |
| **10** | **Pre-Execution Validation** | Schedule Validation | Factory Simulation | Boolean feasibility + violation report | Independently verifies the planned schedule before simulation begins. |
| **11** | **Factory Simulation** | Factory Simulation (`src/simulation/`) | Impact Analysis, Results & Analytics | Execution trace, `Simulation_Runs`, actual `Observations` | Steps through simulated time (`min`), advancing operations and recording simulated actual outcomes. |
| **12** | **Disruption Injection** | Disruption Engine (`src/simulation/`) | Factory Simulation, Impact Analysis | `Machine_Events` / disruption payload | Triggers a machine breakdown (or other disruption) at `t_disruption`, updating machine/resource availability. |
| **13** | **Impact Analysis** | Impact Analysis (`src/rescheduling/`) | Selective Rescheduling | `AffectedOperations`, `LockedOperations`, scope level | Queries the Manufacturing Genome from the disrupted node to isolate directly and indirectly affected operations. |
| **14** | **Selective Rescheduling** | Selective Rescheduling (`src/rescheduling/`) | Schedule Validation | Candidate repaired `Schedule` (linked via `parent_schedule_id`) | Repairs only affected operations (or runs Full Rescheduling for comparison) while freezing completed and locked operations. |
| **15** | **Post-Repair Validation** | Schedule Validation | Rescheduler (if failed) or Simulation (if passed) | Validation Report | Ensures no constraints were broken; triggers **Scope Expansion** (or fallback) if repair failed. |
| **16** | **Results & Analytics** | Results & Analytics (`src/evaluation/`) | Repository, Visualization | `Experiment_Results` records + summary CSV/JSON | Computes makespan, tardiness, cost, energy, utilization, schedule stability, and recovery time across runs. |
| **17** | **Visualization & Dashboard** | Visualization + Dashboard (`app/`) | User / Researcher | Interactive `Plotly` charts in `Streamlit` | Displays Gantt comparisons, Pareto fronts, genome impact paths, and experiment metrics. |

---

## 3. Where Failures May Occur (and How They Are Handled)

Following **Principle 13 (No Silent Failure)** and **Principle 9 (Fallback Mechanisms)**, AMG-DM defines explicit failure handling at every risky boundary:

| Potential Failure Point | Example Failure | Detection Mechanism | Handling Policy |
|---|---|---|---|
| **A. File Ingestion** | Missing CSV file, corrupted UTF-8 encoding, or missing expected column. | Schema & file existence checks in Data Ingestion. | Raise a clear, descriptive error immediately; abort pipeline before validation. |
| **B. Referential & Structural Data Errors** | Order references `PRD99` (nonexistent), negative quantity (`-5`), negative processing time, or precedence cycle (`OP1 -> OP2 -> OP1`). | Data Validation checks (FK checks, range rules, cycle detection). | **Never silently drop rows.** Produce a structured Validation Report listing exact row IDs and errors; block insertion into SQLite. |
| **C. Unit Mismatch** | Processing time accidentally supplied in hours instead of minutes, or missing `kW` rating. | Range/unit assertions against `config/` metadata. | Reject dataset with unit-mismatch warning/error. |
| **D. ML Prediction Anomaly** | Missing feature value, unseen categorical category, or negative predicted duration. | Prediction input validator + post-prediction sanity guard. | Raise input error for missing features; clip/reject impossible predictions (e.g., `predicted_time <= 0`) and log warning. |
| **E. Infeasible Schedule from Optimizer** | A GA/NSGA-II candidate violates machine capacity or precedence. | Independent **Schedule Validation** module. | Reject candidate in fitness evaluation / validation gate; never send an invalid schedule to Factory Simulation. |
| **F. Bounded Selective Repair Failure** | Affected set is too small to absorb a long `M01` breakdown without violating due/capacity constraints. | Schedule Validation returns `is_feasible = False` or unacceptable degradation. | Trigger **Scope Expansion** (widen affected neighborhood); if max scope still fails, execute documented **Fallback** to Full Rescheduling and log `fallback_used=True`. |
| **G. Experiment Reproducibility Drift** | Missing `random_seed` or untracked config change between runs. | `Simulation_Runs` required-field check. | Require explicit `random_seed` and `scenario_id` before any simulation run starts. |
