# 06 — System Architecture & Manufacturing Genome Model

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 2 — System Architecture & Data Schema  
> **Document Purpose:** Define the overall modular system architecture, the Manufacturing Genome graph model, and the 15 core architectural principles guiding implementation.

---

## 1. Architectural Vision (Beginner-Friendly Overview)

Think of **AMG-DM** like a well-organized engineering workshop with specialized stations rather than one giant tangled script:

1. **Data Layer** loads, checks, and stores clean factory facts in an **SQLite** database so nothing gets lost or corrupted.
2. **Genome Layer** loads those facts into a connected **NetworkX** graph (the *Manufacturing Genome*) so the system can see how orders, operations, machines, tools, and events depend on each other.
3. **Intelligence & Planning Layer** uses **Machine Learning** to estimate realistic times, costs, energy, and quality risk, then uses **Scheduling** and **Optimization (GA / NSGA-II)** to build good initial production plans.
4. **Simulation & Adaptation Layer** tests those plans in a virtual factory, injects **Disruptions** (like machine breakdowns), uses **Impact Analysis** on the graph to find only the affected neighborhood, and runs **Selective Rescheduling** followed by independent **Schedule Validation**.
5. **Evaluation & Presentation Layer** compares experiments fairly and presents schedules, trade-offs, and explanations in a **Streamlit** dashboard.

Every module communicates through clear, documented input/output contracts ([`13_interface_contracts.md`](13_interface_contracts.md)) and keeps the system **Python-first, modular, and easy to implement incrementally** from Phase 3 through Phase 15.

---

## 2. System Architecture Diagram

```mermaid
flowchart TB
    subgraph DataLayer["1. Data & Storage Layer"]
        ING["1. Data Ingestion"] --> VAL["2. Data Validation & Processing"]
        VAL --> REPO[("3. Manufacturing Data Repository (SQLite)")]
    end

    subgraph GenomeLayer["2. Knowledge & Prediction Layer"]
        REPO --> GENOME["4. Manufacturing Genome (NetworkX Graph)"]
        REPO --> ML["5. ML Prediction Engine"]
    end

    subgraph PlanningLayer["3. Scheduling & Optimization Layer"]
        GENOME --> SCHED["6. Scheduling Engine"]
        ML --> SCHED
        SCHED --> OPT["7. Optimization Engine (GA / NSGA-II)"]
        OPT --> SVAL["12. Schedule Validation"]
    end

    subgraph DynamicLayer["4. Simulation & Adaptive Rescheduling Layer"]
        SVAL --> SIM["8. Factory Simulation"]
        DIS["9. Disruption Engine"] --> SIM
        SIM --> IMP["10. Impact Analysis"]
        GENOME --> IMP
        DIS --> IMP
        IMP --> RESCH["11. Selective Rescheduling"]
        ML --> RESCH
        RESCH --> SVAL
    end

    subgraph AnalyticsLayer["5. Evaluation & UI Layer"]
        SIM --> RES["13. Results & Analytics"]
        SVAL --> RES
        RES --> REPO
        RES --> VIZ["14. Visualization"]
        VIZ --> DASH["15. Dashboard (Streamlit)"]
    end
```

---

## 3. Manufacturing Genome Data Model (Task 6)

### 3.1 Why Use a Graph Alongside SQLite?

- **SQLite** is ideal for persistent storage, data integrity, and tabular queries.
- **NetworkX** (an in-memory Python graph library) is ideal for **traversing multi-hop relationships** during disruption impact analysis.

For example, when `M01` breaks down, finding every directly and indirectly affected operation in SQL requires repeated recursive joins. In a graph, AMG-DM simply walks outward from the `M01` node along assignment and precedence edges.

> [!NOTE]
> **Why NetworkX instead of Neo4j initially?**  
> For a factory of 4–50 machines and dozens to hundreds of operations, a NetworkX graph builds in milliseconds in Python memory with zero external database servers, no Docker setup, and straightforward unit testing. Neo4j would add unnecessary operational complexity for a student research prototype, though the node/edge model below maps cleanly to Neo4j if scaled industrially later.

---

### 3.2 Node Types

| Node Type | Represents | Key Attributes Stored on Node |
|---|---|---|
| **`Order`** | A customer order (`O001`–`O005`) | `order_id`, `quantity`, `release_time_min`, `due_time_min`, `priority` |
| **`Product`** | A product type (`PRD01`–`PRD05`) | `product_id`, `name`, `complexity` |
| **`Operation`** | A scheduled/routed work step (`OP-O001-2`) | `operation_id`, `sequence_number`, `status`, `planned_start_min`, `planned_end_min` |
| **`Process`** | A manufacturing process (`P01`–`P06`) | `process_id`, `name` |
| **`Machine`** | A physical/virtual workstation (`M01`–`M04`) | `machine_id`, `machine_type`, `hourly_cost_inr`, `power_kw`, `speed_factor`, `status` |
| **`Material`** | Raw material stock (`MAT01`, etc.) | `material_id`, `name`, `available_from_min` |
| **`Tool`** | Cutting tool or fixture (`TL01`, etc.) | `tool_id`, `tool_type`, `condition`, `status` |
| **`Schedule`** | A specific schedule version (`SCH-001`) | `schedule_id`, `schedule_type`, `algorithm`, `status` |
| **`Event`** | A disruption event (`EVT-001`) | `event_id`, `event_type`, `start_time_min`, `duration_min`, `severity` |

---

### 3.3 Relationship Types (Critical Review & Refinement)

Below is a review of the proposed relationship names, confirming what works cleanly and identifying two additions needed so no node type is left disconnected:

| Relationship Edge | Source → Target | Status | Architectural Purpose |
|---|---|---|---|
| `ORDER_CONTAINS_PRODUCT` | `Order` → `Product` | **Keep** | Links a customer demand to the product specification. |
| `PRODUCT_REQUIRES_OPERATION` | `Product` → `Operation` *(template)* | **Refine** | Links a product to its template routing steps; for order-level execution graphs, pair with `ORDER_HAS_OPERATION`. |
| `ORDER_HAS_OPERATION` | `Order` → `Operation` *(instance)* | **Add (Recommended)** | Directly connects an `Order` (`O001`) to its concrete scheduled operation instances (`OP-O001-1`..`5`). |
| `OPERATION_PRECEDES_OPERATION` | `Operation` → `Operation` | **Keep** | Directed precedence edge (`OP-1` must finish before `OP-2`); enables downstream cascade tracing. |
| `OPERATION_REQUIRES_PROCESS` | `Operation` → `Process` | **Keep** | Identifies the manufacturing capability required by an operation. |
| `OPERATION_REQUIRES_MATERIAL` | `Operation` → `Material` | **Keep** | Enables tracing material-delay disruptions to blocked operations. |
| `OPERATION_REQUIRES_TOOL` | `Operation` → `Tool` | **Keep** | Enables tracing tool-failure disruptions to blocked operations. |
| `MACHINE_SUPPORTS_PROCESS` | `Machine` → `Process` | **Keep** | Represents machine capabilities (e.g., `M01` supports `P03` Milling and `P04` Drilling). |
| `OPERATION_COMPATIBLE_WITH_MACHINE` | `Operation` → `Machine` | **Keep** | Direct FJSP eligibility edge (can carry compatibility score as an edge attribute). |
| `OPERATION_ASSIGNED_TO_MACHINE` | `Operation` → `Machine` | **Keep** | Dynamic schedule-state edge showing where an operation is currently scheduled. |
| `SCHEDULE_CONTAINS_OPERATION` | `Schedule` → `Operation` | **Add (Recommended)** | Connects a `Schedule` version node to its scheduled operations so `Schedule` is not an isolated node. |
| `MACHINE_AFFECTED_BY_EVENT` | `Machine` → `Event` *(or `Event` → `Machine`)* | **Keep** | Attaches machine breakdowns/repairs to the affected machine node. |
| `RESOURCE_OR_OP_AFFECTED_BY_EVENT` | `Event` → `Material` / `Tool` / `Operation` | **Add (Recommended)** | Supports non-machine disruptions from Phase 1 (material delay, tool failure, quality rework, processing delay). |

---

### 3.4 Illustrative Manufacturing Genome Subgraph

The diagram below shows how a single breakdown on `M01` connects across `O002` (Bracket) and `O001` (Shaft), while immediately revealing that `O001`'s `Turning` step on `M02` is unaffected and `Drilling` can reroute to `M03`:

```mermaid
flowchart LR
    O1["Order: O001 (Shaft)"] -->|ORDER_CONTAINS_PRODUCT| P1["Product: PRD01 (Shaft)"]
    O1 -->|ORDER_HAS_OPERATION| OP12["Op: OP-O001-2 (Turning)"]
    O1 -->|ORDER_HAS_OPERATION| OP13["Op: OP-O001-3 (Drilling)"]
    OP12 -->|OPERATION_PRECEDES_OPERATION| OP13
    OP12 -->|OPERATION_ASSIGNED_TO_MACHINE| M2["Machine: M02 (Lathe)"]
    OP13 -->|OPERATION_COMPATIBLE_WITH_MACHINE| M1["Machine: M01 (CNC Milling)"]
    OP13 -->|OPERATION_COMPATIBLE_WITH_MACHINE| M3["Machine: M03 (Drilling)"]
    OP13 -->|OPERATION_ASSIGNED_TO_MACHINE| M1

    O2["Order: O002 (Bracket)"] -->|ORDER_HAS_OPERATION| OP22["Op: OP-O002-2 (Milling)"]
    O2 -->|ORDER_HAS_OPERATION| OP23["Op: OP-O002-3 (Drilling)"]
    OP22 -->|OPERATION_PRECEDES_OPERATION| OP23
    OP22 -->|OPERATION_ASSIGNED_TO_MACHINE| M1
    OP23 -->|OPERATION_COMPATIBLE_WITH_MACHINE| M1
    OP23 -->|OPERATION_COMPATIBLE_WITH_MACHINE| M3

    M1 -->|MACHINE_AFFECTED_BY_EVENT| EVT["Event: M01 Breakdown"]
```

### 3.5 Why the Genome Graph Helps Impact Analysis & Selective Rescheduling

When `EVT` hits `M01`:
1. **1-hop lookup** from `M01` along `OPERATION_ASSIGNED_TO_MACHINE` finds directly disrupted operations (`OP-O002-2`, `OP-O001-3`).
2. **Forward traversal** along `OPERATION_PRECEDES_OPERATION` finds downstream operations in the same orders (`OP-O002-3`, `OP-O001-4`, etc.).
3. **Compatibility lookup** along `OPERATION_COMPATIBLE_WITH_MACHINE` reveals that `OP-O001-3` (Drilling) can move to `M03`, whereas `OP-O002-2` (Milling) has no alternative machine and must wait for `M01` repair.
4. **Isolation:** Operations with no active dependency or resource contention path to the affected subgraph (e.g., an already-completed or independent operation on `M02` or `M04`) remain **locked**, preventing unnecessary schedule churn.

---

## 4. Core Architecture Principles (Task 10)

| # | Principle | Explanation | Concrete AMG-DM Example |
|---|---|---|---|
| **1** | **Modular Architecture** | Each capability lives in an independent package with clear interfaces so modules can be developed and tested phase by phase. | `src/prediction/` can be upgraded from Linear Regression to XGBoost without rewriting `src/scheduling/`. |
| **2** | **Separation of Concerns** | Data loading, optimization, simulation, validation, and UI each handle one job only. | The Dashboard (`app/`) never calculates makespan or checks constraints itself; it reads validated outputs from `src/evaluation/`. |
| **3** | **Reproducibility** | Any experiment can be re-run later to yield identical results given the same inputs, config, and seed. | Saving `random_seed = 42`, scenario ID, and config snapshot in `Simulation_Runs` allows exact replay of an `M01` breakdown test. |
| **4** | **Independent Schedule Validation** | The module that checks whether a schedule obeys all 12 rules must be separate from the scheduler/optimizer/rescheduler that created it. | `Schedule Validation` independently checks schedules produced by FIFO, GA, NSGA-II, and Selective Repair using the same strict validator. |
| **5** | **Data Provenance** | Every dataset, model, schedule, and result tracks where it came from and how it was produced. | Each row in `Schedules` records `scenario_id`, `algorithm`, `parent_schedule_id`, and `created_at`. |
| **6** | **Experiment Versioning** | Experimental runs, parameters, and algorithm versions are logged distinctly rather than overwriting old outputs. | Running GA with 50 generations vs. 200 generations writes two separate `Experiment_Results` entries under distinct `experiment_id`s. |
| **7** | **Deterministic Behavior Where Possible** | Graph construction, constraint validation, and KPI formulas must return identical results every time for fixed inputs. | Running the `Schedule Validator` on the same schedule always returns the exact same pass/fail report. |
| **8** | **Explicit Random Seeds** | Stochastic components (synthetic data generation, GA/NSGA-II, random breakdowns) must accept an explicit seed parameter. | Passing `seed=101` to the synthetic generator and `Simulation_Runs.random_seed` guarantees repeatable random disruption timing. |
| **9** | **Fallback Mechanisms** | If an advanced method fails or times out, the system falls back gracefully to a safe baseline and logs the fallback. | If bounded selective repair cannot find a feasible schedule even after maximum scope expansion, it falls back to full rescheduling and flags `fallback_used=True`. |
| **10** | **No Data Leakage** | ML prediction models must never train on future test scenarios, target outcomes disguised as inputs, or post-execution labels. | Processing-time predictors only use pre-execution features (quantity, complexity, machine speed, tool condition, workload), never `actual_end_time` or `cost`. |
| **11** | **Clear Distinction: Predicted vs. Actual Values** | Estimated metrics used during planning must stay strictly separate from actual outcomes observed during simulation. | `Schedules` stores planned/predicted start times and estimated makespan; `Observations` and `Experiment_Results` store simulated actual durations, costs, and tardiness. |
| **12** | **Synthetic vs. Benchmark Data Identification** | Generated synthetic factory data must never be confused with standard external literature benchmarks. | Data folders separate `data/generated/` from `data/benchmarks/`, and `Simulation_Runs` tags `data_source_type`. |
| **13** | **No Silent Failure** | Invalid inputs, broken constraints, or missing foreign keys must raise explicit errors or structured failure reports—never quietly drop rows. | If an operation references an unknown `process_id`, `Data Validation` halts ingestion and writes a clear error report. |
| **14** | **Maintainability** | Readable Python code, typed interfaces, unit tests (`pytest`), and concise documentation make changes safe for a student researcher. | Every module in `src/` has matching unit tests under `tests/` and clear type hints. |
| **15** | **Research Transparency** | Both positive and negative results—including cases where selective rescheduling does *not* beat full rescheduling—are logged and reported honestly. | `Experiment_Results` logs all runs uniformly without filtering out unfavorable selective-repair trials. |
