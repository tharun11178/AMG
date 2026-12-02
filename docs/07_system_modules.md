# 07 — System Modules Specification

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 2 — System Architecture & Data Schema  
> **Document Purpose:** Document all 15 architectural modules in detail—purpose, responsibilities, inputs, outputs, dependencies, explicit boundaries ("what it does NOT do"), and future Python implementation technologies.

---

## Module Overview Table

| # | Module | Planned Package / Location | Primary Phase(s) |
|---:|---|---|---|
| 1 | Data Ingestion | `src/data/` | Phase 4–5 |
| 2 | Data Validation and Processing | `src/data/` | Phase 5 |
| 3 | Manufacturing Data Repository | `src/data/` + SQLite | Phase 3–5 |
| 4 | Manufacturing Genome / Knowledge Graph | `src/genome/` | Phase 6 |
| 5 | ML Prediction Engine | `src/prediction/` | Phase 9–10 |
| 6 | Scheduling Engine | `src/scheduling/` | Phase 7 |
| 7 | Optimization Engine | `src/optimization/` | Phase 11–12 |
| 8 | Factory Simulation | `src/simulation/` | Phase 8 |
| 9 | Disruption Engine | `src/simulation/` | Phase 13 |
| 10 | Impact Analysis | `src/rescheduling/` | Phase 14 |
| 11 | Selective Rescheduling | `src/rescheduling/` | Phase 14 |
| 12 | Schedule Validation | `src/scheduling/` (or `src/evaluation/`) | Phase 7, 14 |
| 13 | Results and Analytics | `src/evaluation/` | Phase 10, 14–15 |
| 14 | Visualization | `src/visualization/` | Phase 15 |
| 15 | Dashboard | `app/` | Phase 15 |

---

## 1. Data Ingestion
- **Purpose:** Read raw/generated factory datasets and configuration files into structured Python objects.
- **Responsibilities:**
  - Load CSV/JSON/YAML factory configuration, orders, machines, processes, routings, and historical observations.
  - Standardize file encoding and column naming conventions on read.
  - Record source file paths and metadata for data provenance.
- **Inputs:** File paths to `config/`, `data/raw/`, `data/generated/`, or `data/benchmarks/`.
- **Outputs:** Raw in-memory `pandas.DataFrame` tables and structured configuration dictionaries.
- **Dependencies:** None (entry-point data layer; Python `pathlib`, `pandas`, `yaml`/`json`).
- **What it does NOT do:** Does not validate business rules, clean bad records, compute schedules, or write directly to SQLite.
- **Future Implementation Technology:** Python, `pandas`, `pyyaml` / `json`.

---

## 2. Data Validation and Processing
- **Purpose:** Guarantee data quality, unit consistency, and schema integrity before data enters the repository or downstream models.
- **Responsibilities:**
  - Validate data types, required columns, nonnegative numbers, and standardized units (`min`, `INR`, `kWh`, `kW`, `units`).
  - Verify referential integrity (e.g., every order's `product_id` exists in `Products`; every routing operation has a valid `process_id`).
  - Detect duplicate IDs, cycles in operation precedence, or missing compatibility entries.
  - Transform raw/cleaned tables into normalized structures ready for SQLite and ML feature assembly.
- **Inputs:** Raw tables from **Data Ingestion** and schema rules from `data/schemas/`.
- **Outputs:** Validated/processed datasets and a structured **Validation Report** (pass/fail, warnings, error details).
- **Dependencies:** Data Ingestion.
- **What it does NOT do:** Does not silently drop invalid rows, invent missing factory rules, or train ML models.
- **Future Implementation Technology:** Python, `pandas`, `numpy` (optionally `pydantic` or JSON Schema).

---

## 3. Manufacturing Data Repository
- **Purpose:** Serve as the single persistent source of truth for factory configuration, orders, observations, schedules, simulation runs, and experiment results.
- **Responsibilities:**
  - Create and manage SQLite tables, primary keys, and foreign keys.
  - Store validated master data, historical observations, versioned schedules, disruption events, and experiment metrics.
  - Provide clean read/write query helpers for all downstream modules.
- **Inputs:** Validated datasets (from Module 2), schedules (Modules 6, 7, 11), simulation logs (Module 8), and analytics results (Module 13).
- **Outputs:** Structured query results (`DataFrame`s / typed Python records) for Genome, ML, Scheduling, and Dashboard.
- **Dependencies:** Data Validation and Processing.
- **What it does NOT do:** Does not perform graph traversals, optimization math, or UI rendering.
- **Future Implementation Technology:** Python `sqlite3` (standard library) + `pandas`.

---

## 4. Manufacturing Genome / Knowledge Graph
- **Purpose:** Represent the factory as a connected graph of entities and relationships to support dependency queries and disruption impact tracing.
- **Responsibilities:**
  - Construct a directed/multi-relational `NetworkX` graph from repository tables.
  - Maintain nodes (`Order`, `Product`, `Operation`, `Process`, `Machine`, `Material`, `Tool`, `Schedule`, `Event`) and typed edges.
  - Update dynamic assignment and event edges when schedules change or disruptions occur.
  - Provide graph query helpers (e.g., downstream precedence traversal, compatible machine lookup, neighborhood expansion).
- **Inputs:** Validated factory entities, compatibility mappings, current schedule assignments, and active disruption events.
- **Outputs:** In-memory `NetworkX` Manufacturing Genome graph and subgraph query results.
- **Dependencies:** Manufacturing Data Repository.
- **What it does NOT do:** Does not persist long-term historical tables, train ML models, or decide optimization scores on its own.
- **Future Implementation Technology:** Python, `networkx`.

---

## 5. ML Prediction Engine
- **Purpose:** Predict operation-level manufacturing outcomes before execution using historical/synthetic observation data.
- **Responsibilities:**
  - Build leak-free feature vectors from operation, order, product, material, machine, and workload attributes.
  - Train, evaluate, and save predictive models for **processing time (`min`)**, **production cost (`INR`)**, **energy consumption (`kWh`)**, and **quality risk** (probability/label).
  - Serve predictions during scheduling, optimization, and rescheduling.
- **Inputs:** Historical `Observations` (for training) and candidate `(operation, machine, factory_state)` feature sets (for inference).
- **Outputs:** Predicted processing time, predicted cost, predicted energy, quality-risk score, and model evaluation metrics.
- **Dependencies:** Manufacturing Data Repository (validated historical observations).
- **What it does NOT do:** Does not schedule operations, resolve machine conflicts, or overwrite actual simulation outcomes.
- **Future Implementation Technology:** Python, `scikit-learn`, `xgboost`, `pandas`, `numpy`, `joblib`.

---

## 6. Scheduling Engine
- **Purpose:** Generate an initial **feasible** production schedule that satisfies all 12 manufacturing constraints.
- **Responsibilities:**
  - Assign each operation to one compatible machine (Machine Selection).
  - Determine start and end times obeying precedence, release times, material availability, and capacity = 1 (Sequencing & Timing).
  - Implement fast constructive heuristics (e.g., FIFO, SPT, Earliest Due Date) as baseline schedules and initial seeds for optimization.
- **Inputs:** Orders, operations, operation precedence, machine definitions, compatibility rules, and predicted durations/costs (from Module 5).
- **Outputs:** Candidate baseline `Schedule` and `Schedule_Operations` assignment list.
- **Dependencies:** Manufacturing Data Repository, Manufacturing Genome, ML Prediction Engine.
- **What it does NOT do:** Does not perform evolutionary multi-objective search (handled by Module 7) or simulate real-time breakdowns (Module 8).
- **Future Implementation Technology:** Python, `numpy`, `pandas`.

---

## 7. Optimization Engine
- **Purpose:** Improve initial feasible schedules across single or multiple competing manufacturing objectives.
- **Responsibilities:**
  - Run single-objective **Genetic Algorithm (GA)** optimization (e.g., minimizing makespan or weighted tardiness + cost).
  - Run multi-objective **NSGA-II** optimization to discover a Pareto front trading off makespan, tardiness, production cost, and energy consumption.
  - Respect machine–operation compatibility and precedence encoding so candidate schedules remain valid.
- **Inputs:** Initial feasible schedule(s) or problem encoding, objective configuration, and ML predictions.
- **Outputs:** Optimized schedule (GA) or Pareto set of non-dominated schedules (NSGA-II) with convergence logs.
- **Dependencies:** Scheduling Engine, ML Prediction Engine, Schedule Validation.
- **What it does NOT do:** Does not execute the schedule over simulated time or handle disruption event injection.
- **Future Implementation Technology:** Python, custom GA implementation, `pymoo` (for NSGA-II), `numpy`.

---

## 8. Factory Simulation
- **Purpose:** Execute a planned schedule over simulated time (`min`) to observe real-like shop-floor progression and actual outcomes.
- **Responsibilities:**
  - Advance simulation clock from `t = 0` across the planning horizon using an explicit random seed.
  - Track machine states (`Idle`, `Busy`, `Down`) and operation states (`Waiting`, `Running`, `Completed`, `Interrupted`).
  - Simulate actual processing durations, costs, energy, and quality outcomes (distinguished clearly from predicted estimates).
  - Trigger disruption callbacks and invoke impact analysis / rescheduling when events occur.
- **Inputs:** Approved `Schedule`, factory configuration, random seed, and disruption event schedule/rules (Module 9).
- **Outputs:** Execution trace, `Simulation_Runs` record, updated operation statuses, and simulated actual `Observations`.
- **Dependencies:** Manufacturing Data Repository, Disruption Engine, Schedule Validation.
- **What it does NOT do:** Does not invent optimization heuristics or plot UI charts.
- **Future Implementation Technology:** Python (discrete-event or time-stepped simulation engine).

---

## 9. Disruption Engine
- **Purpose:** Model and inject unexpected manufacturing disturbances into the Factory Simulation in a controlled, reproducible way.
- **Responsibilities:**
  - Generate or load scripted/stochastic `Machine_Events` and disruption scenarios (starting with **Machine Breakdown**, plus repair, material delay, urgent order arrival, processing-time delay, quality rework, and tool failure).
  - Emit structured disruption payloads at designated simulation timestamps.
- **Inputs:** Scenario configuration, random seed, simulation clock/state.
- **Outputs:** Structured `Machine_Events` / disruption event objects (`event_id`, type, target entity, start time, duration, severity).
- **Dependencies:** Factory Simulation, scenario configurations (`config/`).
- **What it does NOT do:** Does not decide how to repair the schedule or compute affected operation sets.
- **Future Implementation Technology:** Python, `numpy.random` (seeded).

---

## 10. Impact Analysis
- **Purpose:** Analyze a disruption event using the Manufacturing Genome to determine what is affected and define a bounded repair scope.
- **Responsibilities:**
  - Map the disruption event to the corresponding node(s) in the Manufacturing Genome (`Machine`, `Tool`, `Material`, or `Operation`).
  - Separate operations into **Completed (immutable)**, **Directly Affected**, **Indirectly Affected**, and **Unaffected (locked)**.
  - Support **Scope Expansion** by expanding the affected operation neighborhood (hop-by-hop) if initial selective repair fails or degrades too far.
- **Inputs:** Active `Schedule`, current execution state (at `t_disruption`), Manufacturing Genome graph, and disruption event.
- **Outputs:** `AffectedOperations` set, `LockedOperations` set, repair scope level, and dependency trace explanation.
- **Dependencies:** Manufacturing Genome, Factory Simulation, Disruption Engine.
- **What it does NOT do:** Does not compute new machine assignments or start times—only identifies *what* needs repair and *why*.
- **Future Implementation Technology:** Python, `networkx`.

---

## 11. Selective Rescheduling
- **Purpose:** Repair the schedule after a disruption by modifying operations inside the affected scope while keeping unaffected operations locked—and provide a Full Rescheduling baseline for fair comparison.
- **Responsibilities:**
  - Keep all completed operations and unaffected locked operations fixed (`Constraint 10`).
  - Re-route flexible operations to compatible healthy machines (e.g., moving Drilling from `M01` to `M03`) and/or adjust start times for the affected set.
  - Request scope expansion from Impact Analysis if bounded repair is infeasible or exceeds quality thresholds; fall back safely if max scope is reached.
  - Also run **Full Rescheduling** (re-solving all uncompleted operations) under identical conditions as the experimental control baseline.
- **Inputs:** Active `Schedule`, `AffectedOperations` & `LockedOperations` from Impact Analysis, disruption constraints, and ML predictions.
- **Outputs:** Candidate repaired `Schedule` (new version linked to `parent_schedule_id`), repair scope used, and recovery compute time.
- **Dependencies:** Impact Analysis, ML Prediction Engine, Scheduling/Optimization utilities, Schedule Validation.
- **What it does NOT do:** Does not override completed history or bypass independent Schedule Validation.
- **Future Implementation Technology:** Python, `numpy` (custom repair heuristics / local GA / `pymoo`).

---

## 12. Schedule Validation
- **Purpose:** Act as an independent, strict referee verifying whether any schedule obeys all 12 Phase 1 manufacturing constraints.
- **Responsibilities:**
  - Check operation precedence, machine capacity (`<= 1` concurrent op), machine–operation compatibility, release times, disruption unavailability windows, nonnegative durations, material readiness, and immutability of completed operations during rescheduling.
  - Compute objective values and flag any violations with exact operation/machine IDs.
- **Inputs:** Candidate `Schedule`, factory constraints, compatibility table, disruption intervals, and (for repairs) pre-disruption completed operations.
- **Outputs:** Boolean feasibility flag + detailed **Schedule Validation Report** (list of violations, if any).
- **Dependencies:** Manufacturing Data Repository (constraints & master data).
- **What it does NOT do:** Does not modify or "fix" broken schedules silently—only accepts or rejects with reasons.
- **Future Implementation Technology:** Python, `pytest`-tested deterministic validation functions.

---

## 13. Results and Analytics
- **Purpose:** Aggregate simulation logs and compare algorithms fairly across performance, stability, and recovery metrics.
- **Responsibilities:**
  - Compute standardized KPIs: makespan (`min`), total tardiness (`min`), total cost (`INR`), total energy (`kWh`), machine utilization (`%`), **schedule stability** (changed machine assignments & start-time shifts), and **disruption recovery time**.
  - Compare Baseline vs. GA vs. NSGA-II and **Graph-Guided Selective Rescheduling vs. Full Rescheduling**.
  - Persist benchmark summaries into `Experiment_Results` and `results/`.
- **Inputs:** Validated schedules, `Simulation_Runs`, actual execution logs, baseline/repaired schedule pairs.
- **Outputs:** `Experiment_Results` database rows and summary comparison tables.
- **Dependencies:** Manufacturing Data Repository, Factory Simulation, Schedule Validation.
- **What it does NOT do:** Does not alter raw simulation metrics or hide unfavorable experiment runs.
- **Future Implementation Technology:** Python, `pandas`, `numpy`, `scipy` (optional stats).

---

## 14. Visualization
- **Purpose:** Generate clear, reusable interactive charts and graph visuals from validated analytics and schedules.
- **Responsibilities:**
  - Render Gantt charts (pre-disruption vs. post-disruption schedules highlighting moved/shifted operations).
  - Plot Pareto fronts (NSGA-II trade-offs: cost vs. makespan vs. energy).
  - Visualize Manufacturing Genome subgraphs and affected-operation cascade paths.
  - Plot selective vs. full rescheduling comparison charts (stability vs. recovery quality).
- **Inputs:** `Schedule_Operations`, `Experiment_Results`, Manufacturing Genome subgraphs, ML evaluation metrics.
- **Outputs:** `Plotly` figure objects / exportable image or HTML artifacts.
- **Dependencies:** Results and Analytics, Manufacturing Genome.
- **What it does NOT do:** Does not run scheduling algorithms or manage web page layout state.
- **Future Implementation Technology:** Python, `plotly` (plus `matplotlib` if needed for static report figures).

---

## 15. Dashboard
- **Purpose:** Provide an interactive browser interface for inspecting factory configurations, running simulated scenarios, exploring explanations, and reviewing experiment comparisons.
- **Responsibilities:**
  - Present multi-page views for Factory Overview, Genome Explorer, ML Predictions, Schedule & Pareto Viewer, Disruption Simulator, and Selective vs. Full Rescheduling Explainability.
  - Allow the user/evaluator to select scenarios, inspect why specific operations were selected for repair, and view validation status.
- **Inputs:** User UI selections + outputs from Visualization, Results and Analytics, and Repository.
- **Outputs:** Interactive web dashboard views.
- **Dependencies:** Visualization, Results and Analytics, Manufacturing Data Repository.
- **What it does NOT do:** Does not contain core business logic, constraint checks, or database schema definitions inside UI code.
- **Future Implementation Technology:** Python, `streamlit`.
