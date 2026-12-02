# 09 — SQLite Relational Database Schema

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 2 — System Architecture & Data Schema  
> **Document Purpose:** Define the initial SQLite relational schema (all 15 core tables + normalized capability junction table), critically review Task 4 proposed fields, eliminate duplication, and replace raw JSON/text lists with proper relational normalization.

> [!NOTE]
> No `.sqlite` or `.db` database files are created in Phase 2. SQLite uses standard types (`TEXT`, `INTEGER`, `REAL`). Boolean flags are stored as `INTEGER` (`0` = False, `1` = True) with `CHECK` constraints in Phase 3/4 DDL.

---

## 1. Critical Schema Review (Normalization & Deduplication)

Before listing the tables, here is the architectural review of the initial proposed fields:

### 1.1 Fields Normalized into Separate Tables (Instead of JSON/Text)
- **`Machines.capabilities` → Normalized into `Machine_Process_Capabilities`:**  
  Storing `"Milling, drilling"` or `["P03", "P04"]` as text/JSON inside `Machines` makes SQL queries fragile and violates First Normal Form (1NF). Moving capabilities into a junction table `Machine_Process_Capabilities(machine_id, process_id)` links `Machines` directly to `Processes`. *(A human-readable `description` column can remain on `Machines` for display only.)*
- **`Products.material` → Foreign Key `material_id` referencing `Materials`:**  
  Because a dedicated `Materials` table exists, `Products` stores `material_id` rather than duplicating raw material strings like `"Carbon Steel"`.
- **`Operations.required_tool` → Foreign Key `required_tool_id` referencing `Tools`:**  
  Links directly to `Tools(tool_id)` so tool failures (`Scenario 7`) can cleanly query all operations blocked by a broken tool.

### 1.2 Fields Removed or Refined to Prevent Duplication
- **`Observations` static feature duplication:**  
  The draft proposal included `process_id`, `product_id`, `material_id`, `quantity`, `complexity`, and `machine_speed` inside `Observations`. All six already exist in `Operations`, `Orders`, `Products`, `Materials`, and `Machines`. Storing them again in `Observations` causes **data duplication** and update anomalies. In SQLite, `Observations` stores only foreign keys (`operation_id`, `machine_id`, `tool_id`, `scenario_id`) plus **observation-time dynamic state and actual outcomes** (`tool_condition`, `workload`, `actual_processing_time_min`, `actual_cost_inr`, `actual_energy_kwh`, `quality_label`). When training ML models, a SQL `JOIN` (or pandas merge) constructs the full feature table cleanly without duplicating stored data.
- **`Operations.quantity` vs. `Orders.quantity`:**  
  In normal batch scheduling, every operation of order `O001` processes `Orders.quantity` (`20` units), so storing `quantity` on every operation duplicates `Orders.quantity`. However, for **Scenario 6 (Quality Failure and Rework)**, a rework operation may only reprocess `3` defective units out of `20`. Therefore, `Operations` omits duplicate `quantity` for standard steps and instead includes an optional **`rework_quantity`** (`INTEGER`, nullable) that is `NULL` for normal operations (meaning inherit `Orders.quantity`) and populated only for rework steps.
- **`Schedules` vs. `Simulation_Runs` vs. `Experiment_Results`:**  
  To support **version tracking**, **reproducibility**, and **predicted vs. actual separation**:
  - `Schedules` adds `parent_schedule_id` (self-FK for tracing a repaired schedule back to its baseline) and `schedule_type` (`baseline`, `ga`, `nsga2`, `selective_repair`, `full_reschedule`). Metrics on `Schedules` are explicitly labeled as **planned/predicted** estimates.
  - `Schedule_Operations` adds `is_locked` (`0`/`1`) so Constraint 10 (*Completed/unaffected operations are immutable*) is explicitly trackable.
  - `Simulation_Runs` includes `random_seed` and `data_source_type` (`synthetic` vs. `benchmark`).
  - `Experiment_Results` stores **actual evaluated outcomes**, including `schedule_stability` and `recovery_time_sec`.

---

## 2. Detailed Table Definitions

### Table 1: `Materials`
**Purpose:** Master catalog of raw materials used by products and affected by material delivery delays.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `material_id` | `TEXT` | Yes | — | No | Unique identifier for the material | `MAT01` |
| `name` | `TEXT` | No | — | No | Material name | `Carbon Steel` |
| `grade` | `TEXT` | No | — | Yes | Simulated alloy/grade code | `EN8` |
| `hardness_factor` | `REAL` | No | — | No | Relative machinability/hardness multiplier (`> 0`) | `1.15` |
| `unit_cost_inr` | `REAL` | No | — | Yes | Simulated raw material cost per unit (`INR`) | `120.0` |
| `available_from_min` | `REAL` | No | — | No | Earliest availability time in simulation (`min`) | `0.0` |

---

### Table 2: `Products`
**Purpose:** Master catalog of the 5 product categories (`PRD01`–`PRD05`) and their intrinsic attributes.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `product_id` | `TEXT` | Yes | — | No | Unique product identifier | `PRD01` |
| `name` | `TEXT` | No | — | No | Product category name | `Shaft` |
| `material_id` | `TEXT` | No | `Materials(material_id)` | No | Primary raw material required | `MAT01` |
| `complexity_level` | `TEXT` | No | — | No | Categorical complexity (`Low`, `Low-Medium`, `Medium`, `High`) | `Medium` |
| `complexity_score` | `REAL` | No | — | No | Numeric complexity score for ML features (`1.0`–`5.0`) | `3.0` |
| `description` | `TEXT` | No | — | Yes | Plain-English description of the product | `Cylindrical power-transmission shaft` |

---

### Table 3: `Orders`
**Purpose:** Customer order demand records specifying what product, how many units, timing windows, and priority.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `order_id` | `TEXT` | Yes | — | No | Unique order identifier | `O001` |
| `product_id` | `TEXT` | No | `Products(product_id)` | No | Ordered product type | `PRD01` |
| `quantity` | `INTEGER` | No | — | No | Number of units requested (`> 0`, `units`) | `20` |
| `release_time_min` | `REAL` | No | — | No | Earliest allowed start time (`min`, `>= 0`) | `0.0` |
| `due_time_min` | `REAL` | No | — | No | Target completion deadline (`min`, `> release_time_min`) | `480.0` |
| `priority_label` | `TEXT` | No | — | No | Priority category (`Normal`, `Medium`, `High`, `Urgent`) | `High` |
| `priority_weight` | `REAL` | No | — | No | Numeric priority weight (`> 0`) for weighted tardiness | `3.0` |
| `is_urgent_arrival` | `INTEGER` | No | — | No | `1` if injected dynamically mid-shift, else `0` | `0` |

---

### Table 4: `Machines`
**Purpose:** Defines available factory workstations (`M01`–`M04`, plus any future/virtual stations) and their cost, power, and speed parameters.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `machine_id` | `TEXT` | Yes | — | No | Unique machine identifier | `M01` |
| `name` | `TEXT` | No | — | No | Human-readable machine name | `CNC Milling Machine` |
| `machine_type` | `TEXT` | No | — | No | Machine category | `CNC Milling` |
| `hourly_cost_inr` | `REAL` | No | — | No | Simulated operating cost (`INR/hour`, `>= 0`) | `500.0` |
| `power_kw` | `REAL` | No | — | No | Simulated rated operating power (`kW`, `>= 0`) | `8.0` |
| `speed_factor` | `REAL` | No | — | No | Relative processing speed multiplier (`1.0` = nominal) | `1.10` |
| `status` | `TEXT` | No | — | No | Current/initial operational state (`Available`, `Down`, `Maintenance`) | `Available` |
| `is_virtual_station` | `INTEGER` | No | — | No | `0` for physical machines; `1` if modeling provisional pre/post stages | `0` |

*(Note: `capabilities` text is intentionally omitted from `Machines` and normalized into `Machine_Process_Capabilities` below.)*

---

### Table 5: `Processes`
**Purpose:** Master list of manufacturing process types (`P01`–`P06`).

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `process_id` | `TEXT` | Yes | — | No | Unique process identifier | `P04` |
| `name` | `TEXT` | No | — | No | Process name | `Drilling` |
| `description` | `TEXT` | No | — | Yes | Explanation of the manufacturing step | `Creating or enlarging round holes` |

---

### Table 5b: `Machine_Process_Capabilities` *(Normalized Junction Table)*
**Purpose:** Replaces multi-valued `Machines.capabilities` text/JSON with a normalized M:N mapping between `Machines` and `Processes`.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `machine_id` | `TEXT` | Yes (Composite) | `Machines(machine_id)` | No | Machine offering the capability | `M01` |
| `process_id` | `TEXT` | Yes (Composite) | `Processes(process_id)` | No | Supported manufacturing process | `P04` |
| `efficiency_factor` | `REAL` | No | — | No | Relative efficiency of this machine on this process (`> 0`) | `1.0` |

---

### Table 6: `Tools`
**Purpose:** Catalog of cutting tools and fixtures required by operations (supports Tool Failure disruption scenarios).

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `tool_id` | `TEXT` | Yes | — | No | Unique tool identifier | `TL01` |
| `name` | `TEXT` | No | — | No | Tool name/specification | `Carbide End Mill 10mm` |
| `tool_type` | `TEXT` | No | — | No | Tool category (`Mill`, `Drill`, `LatheInsert`, `GrindWheel`, `Gauge`) | `Mill` |
| `condition_score` | `REAL` | No | — | No | Health/wear index (`0.0` worn to `1.0` new) | `0.95` |
| `status` | `TEXT` | No | — | No | Availability state (`Available`, `Failed`, `Replacing`) | `Available` |

---

### Table 7: `Operations`
**Purpose:** Concrete operation instances belonging to customer orders (each order has 4–8 sequenced operations).

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `operation_id` | `TEXT` | Yes | — | No | Unique operation instance ID | `OP-O001-3` |
| `order_id` | `TEXT` | No | `Orders(order_id)` | No | Parent order ID | `O001` |
| `process_id` | `TEXT` | No | `Processes(process_id)` | No | Required process (`P01`–`P06`) | `P04` |
| `required_tool_id` | `TEXT` | No | `Tools(tool_id)` | Yes | Required cutting tool/fixture (`NULL` if none) | `TL03` |
| `sequence_number` | `INTEGER` | No | — | No | Step order within the order's routing (`>= 1`) | `3` |
| `operation_name` | `TEXT` | No | — | No | Descriptive label for the step | `Drill axial pinhole` |
| `nominal_duration_min` | `REAL` | No | — | No | Baseline expected processing time (`min`, `>= 0`) | `35.0` |
| `is_rework` | `INTEGER` | No | — | No | `1` if dynamically added due to quality failure, else `0` | `0` |
| `rework_quantity` | `INTEGER` | No | — | Yes | Set only if rework covers fewer units than `Orders.quantity` | `NULL` |

*(Note: `product_id` and standard `quantity` are omitted to avoid duplicating `Orders` attributes.)*

---

### Table 8: `Operation_Precedence`
**Purpose:** Represents directed precedence edges (`predecessor -> successor`) so both linear and branching/DAG routings are supported.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `predecessor_op_id` | `TEXT` | Yes (Composite) | `Operations(operation_id)` | No | Operation that must complete first | `OP-O001-2` |
| `successor_op_id` | `TEXT` | Yes (Composite) | `Operations(operation_id)` | No | Operation that depends on predecessor completion | `OP-O001-3` |
| `dependency_type` | `TEXT` | No | — | No | Dependency rule (`Finish-to-Start` initially) | `Finish-to-Start` |

*(Justification: Using an explicit edge table rather than relying solely on `sequence_number` lets AMG-DM represent parallel/branching operations or inserted rework steps cleanly—satisfying Task 12 Check #7.)*

---

### Table 9: `Operation_Machine_Compatibility`
**Purpose:** Stores operation-specific eligibility and compatibility scores across machines (supports Flexible Job Shop machine selection).

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `operation_id` | `TEXT` | Yes (Composite) | `Operations(operation_id)` | No | Operation to be executed | `OP-O001-3` |
| `machine_id` | `TEXT` | Yes (Composite) | `Machines(machine_id)` | No | Candidate machine | `M03` |
| `supported_flag` | `INTEGER` | No | — | No | `1` if machine is allowed to run this op, `0` otherwise | `1` |
| `compatibility_score` | `REAL` | No | — | No | Suitability/preference score (`0.0` to `1.0`) | `0.95` |
| `estimated_duration_min` | `REAL` | No | — | Yes | Optional machine-specific nominal time (`min`) | `38.0` |

---

### Table 10: `Observations`
**Purpose:** Historical or simulated actual execution records used to train and evaluate ML prediction models (strictly actual outcomes, separated from predictions).

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `observation_id` | `TEXT` | Yes | — | No | Unique observation record ID | `OBS-00014` |
| `operation_id` | `TEXT` | No | `Operations(operation_id)` | No | Executed operation (`joins` to order, product, process, material) | `OP-O001-3` |
| `machine_id` | `TEXT` | No | `Machines(machine_id)` | No | Machine that executed the operation | `M03` |
| `scenario_id` | `TEXT` | No | — | No | Dataset generation / simulation scenario identifier | `SCN-BASE-01` |
| `tool_condition` | `REAL` | No | — | No | Tool health at execution start (`0.0`–`1.0`) | `0.88` |
| `machine_workload` | `REAL` | No | — | No | Queue/utilization load on machine at execution (`0.0`–`1.0`) | `0.65` |
| `actual_processing_time_min` | `REAL` | No | — | No | Observed duration (`min`, `>= 0`) | `41.2` |
| `actual_cost_inr` | `REAL` | No | — | No | Observed operating cost (`INR`, `>= 0`) | `171.67` |
| `actual_energy_kwh` | `REAL` | No | — | No | Observed energy consumed (`kWh`, `>= 0`) | `2.75` |
| `quality_label` | `TEXT` | No | — | No | Observed quality outcome (`Pass` / `Rework` / `Fail` or risk tier) | `Pass` |

---

### Table 11: `Machine_Events`
**Purpose:** Logs disruption and recovery events (machine breakdowns, repairs, and resource faults) for simulation replay and genome attachment.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `event_id` | `TEXT` | Yes | — | No | Unique event identifier | `EVT-001` |
| `scenario_id` | `TEXT` | No | — | No | Scenario identifier to which event belongs | `SCN-BD-M01` |
| `machine_id` | `TEXT` | No | `Machines(machine_id)` | Yes | Affected machine (`NULL` only for non-machine events such as material delay) | `M01` |
| `event_type` | `TEXT` | No | — | No | One of Phase 1's 7 types (`MachineBreakdown`, `MachineRepair`, `MaterialDelay`, `UrgentOrder`, `ProcessingDelay`, `QualityFailure`, `ToolFailure`) | `MachineBreakdown` |
| `start_time_min` | `REAL` | No | — | No | Simulation time event begins (`min`, `>= 0`) | `150.0` |
| `duration_min` | `REAL` | No | — | Yes | Unavailable/delay duration (`min`, `>= 0`; `NULL` for instantaneous arrivals) | `60.0` |
| `severity` | `TEXT` | No | — | No | Severity level (`Low`, `Medium`, `High`, `Critical`) | `High` |
| `description` | `TEXT` | No | — | Yes | Human-readable event description | `Spindle motor fault on M01` |

---

### Table 12: `Schedules`
**Purpose:** Stores versioned schedule headers (baseline, GA, NSGA-II, selective repair, full reschedule) with planned/predicted aggregate KPIs.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `schedule_id` | `TEXT` | Yes | — | No | Unique schedule version ID | `SCH-002` |
| `parent_schedule_id` | `TEXT` | No | `Schedules(schedule_id)` | Yes | Previous schedule this version repaired or optimized (`NULL` for initial) | `SCH-001` |
| `scenario_id` | `TEXT` | No | — | No | Factory/disruption scenario identifier | `SCN-BD-M01` |
| `schedule_type` | `TEXT` | No | — | No | Role (`initial_baseline`, `ga_optimized`, `nsga2_pareto`, `selective_repaired`, `full_rescheduled`) | `selective_repaired` |
| `algorithm` | `TEXT` | No | — | No | Exact solver/heuristic name | `graph_selective_repair_v1` |
| `created_at` | `TEXT` | No | — | No | ISO-8601 creation timestamp | `2026-11-28T11:30:00Z` |
| `status` | `TEXT` | No | — | No | Lifecycle status (`Candidate`, `Validated`, `Active`, `Superseded`, `Invalid`) | `Validated` |
| `planned_makespan_min` | `REAL` | No | — | Yes | Planned/predicted total makespan (`min`) | `512.0` |
| `planned_tardiness_min` | `REAL` | No | — | Yes | Planned/predicted total tardiness (`min`) | `15.0` |
| `planned_cost_inr` | `REAL` | No | — | Yes | Planned/predicted total machine cost (`INR`) | `14250.0` |
| `planned_energy_kwh` | `REAL` | No | — | Yes | Planned/predicted total energy (`kWh`) | `198.5` |

---

### Table 13: `Schedule_Operations`
**Purpose:** Stores individual operation-to-machine time assignments inside a specific schedule version.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `schedule_id` | `TEXT` | Yes (Composite) | `Schedules(schedule_id)` | No | Schedule version ID | `SCH-002` |
| `operation_id` | `TEXT` | Yes (Composite) | `Operations(operation_id)` | No | Assigned operation ID | `OP-O001-3` |
| `machine_id` | `TEXT` | No | `Machines(machine_id)` | No | Assigned compatible machine | `M03` |
| `start_time_min` | `REAL` | No | — | No | Planned start timestamp (`min`, `>= 0`) | `160.0` |
| `end_time_min` | `REAL` | No | — | No | Planned end timestamp (`min`, `>= start_time_min`) | `198.0` |
| `status` | `TEXT` | No | — | No | Assignment status (`Planned`, `Completed`, `Reassigned`, `Shifted`, `Locked`) | `Reassigned` |
| `is_locked` | `INTEGER` | No | — | No | `1` if frozen/immutable during rescheduling (Constraint 10) | `0` |

---

### Table 14: `Simulation_Runs`
**Purpose:** Tracks each reproducible simulation execution, including random seed, scenario, initial schedule, and data provenance.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `simulation_id` | `TEXT` | Yes | — | No | Unique simulation run ID | `SIM-20261128-01` |
| `scenario_id` | `TEXT` | No | — | No | Scenario identifier executed | `SCN-BD-M01` |
| `schedule_id` | `TEXT` | No | `Schedules(schedule_id)` | No | Initial schedule fed into simulation | `SCH-001` |
| `random_seed` | `INTEGER` | No | — | No | Explicit RNG seed for reproducibility | `42` |
| `data_source_type` | `TEXT` | No | — | No | Provenance tag (`synthetic` or `benchmark`) | `synthetic` |
| `start_time_min` | `REAL` | No | — | No | Simulation horizon start (`min`) | `0.0` |
| `end_time_min` | `REAL` | No | — | Yes | Simulated completion time (`min`) | `535.0` |
| `status` | `TEXT` | No | — | No | Run state (`Running`, `Completed`, `Failed`) | `Completed` |

---

### Table 15: `Experiment_Results`
**Purpose:** Records standardized, comparable experimental outcomes across scheduling and rescheduling algorithms.

| Column Name | Data Type | PK | FK | Nullable | Description | Example Value |
|---|---|---|---|---|---|---|
| `experiment_id` | `TEXT` | Yes | — | No | Unique experiment result ID | `EXP-001` |
| `simulation_id` | `TEXT` | No | `Simulation_Runs(simulation_id)` | No | Parent simulation execution | `SIM-20261128-01` |
| `evaluated_schedule_id` | `TEXT` | No | `Schedules(schedule_id)` | Yes | Final/repaired schedule version evaluated | `SCH-002` |
| `algorithm_name` | `TEXT` | No | — | No | Tested method (`ga`, `nsga2`, `selective_repair`, `full_reschedule`) | `selective_repair` |
| `makespan_min` | `REAL` | No | — | No | Actual simulated makespan (`min`) | `535.0` |
| `tardiness_min` | `REAL` | No | — | No | Actual simulated total tardiness (`min`) | `22.0` |
| `cost_inr` | `REAL` | No | — | No | Actual simulated total cost (`INR`) | `14620.0` |
| `energy_kwh` | `REAL` | No | — | No | Actual simulated total energy (`kWh`) | `204.1` |
| `machine_utilization_pct` | `REAL` | No | — | No | Average machine active utilization (`0.0`–`100.0`) | `71.4` |
| `schedule_stability` | `REAL` | No | — | Yes | Stability score (`0.0`–`1.0`, higher = fewer unnecessary changes) | `0.88` |
| `recovery_time_sec` | `REAL` | No | — | Yes | Wall-clock compute time to produce repaired schedule (`sec`) | `0.18` |
| `runtime_sec` | `REAL` | No | — | No | Total algorithm runtime (`sec`) | `0.42` |
| `is_feasible` | `INTEGER` | No | — | No | `1` if verified feasible by Schedule Validation, else `0` | `1` |
| `repair_scope_level` | `INTEGER` | No | — | Yes | Number of graph expansion hops used (`0`/`1`/`2`... for selective repair) | `1` |
| `fallback_used` | `INTEGER` | No | — | No | `1` if selective repair fell back to full rescheduling, else `0` | `0` |
