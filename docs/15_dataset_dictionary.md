# 15 — Dataset Data Dictionary (All 15 Tables)

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 3 — Factory Dataset Design  
> **Document Purpose:** Complete column-by-column data dictionary, critical field reviews, illustrative V1 examples, and cross-table integrity rules for all 15 CSV datasets.

> [!WARNING]
> All example values below are **simulated illustrative assumptions** for design verification. No actual CSV files are generated in Phase 3.

---

## Summary Index of All 15 Datasets

| # | File Name | Category | Expected Rows (V1 Debug) | Primary Key |
|---:|---|---|---:|---|
| 1 | `machines.csv` | Master | 4 | `machine_id` |
| 2 | `products.csv` | Master | 5 | `product_id` |
| 3 | `processes.csv` | Master | 6 | `process_id` |
| 4 | `materials.csv` | Master | 5–7 | `material_id` |
| 5 | `tools.csv` | Master | 6–10 | `tool_id` |
| 6 | `orders.csv` | Transactional | 5 | `order_id` |
| 7 | `operations.csv` | Transactional | 20–40 (25 in Phase 1 example) | `operation_id` |
| 8 | `operation_precedence.csv` | Transactional | 15–35 (20 in Phase 1 example) | `(predecessor_operation_id, successor_operation_id)` |
| 9 | `operation_machine_compatibility.csv` | Transactional | 40–100 | `(operation_id, machine_id)` |
| 10 | `observations.csv` | Observation (ML) | 100–300 | `observation_id` |
| 11 | `machine_events.csv` | Dynamic Event | 10–20 | `event_id` |
| 12 | `schedules.csv` | Schedule | 5–20 | `schedule_id` |
| 13 | `schedule_operations.csv` | Schedule | 100–500 | `(schedule_id, operation_id)` |
| 14 | `simulation_runs.csv` | Simulation | 5–20 | `simulation_id` |
| 15 | `experiment_results.csv` | Experiment Result | 10–40 | `experiment_id` |

---

## 1. `machines.csv` (Task 3)
- **Purpose:** Defines all simulated machines, operating costs, power ratings, speed, and reliability parameters.
- **Expected Rows (V1):** `4` (`M01`–`M04`).
- **Data Source:** `Simulated baseline configuration (Phase 1 assumptions)`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `machine_id` | `string` | — | Required | **PK** | Unique machine identifier | `M01` | Pattern `^M[0-9]{2,3}$`, unique |
| `machine_name` | `string` | — | Required | — | Human-readable machine name | `CNC Milling` | Non-empty |
| `machine_type` | `string` | — | Required | — | Categorical machine class (`Milling`, `Turning`, `Drilling`, `Grinding`) | `Milling` | Enum |
| `speed_factor` | `float` | multiplier | Required | — | Relative speed (`1.0` = nominal; `>1.0` faster) | `1.0` | `0.2 <= x <= 3.0` |
| `hourly_cost` | `float` | `INR/hour` | Required | — | Simulated hourly operating cost | `500.0` | `>= 0` |
| `power_kw` | `float` | `kW` | Required | — | Simulated operating power consumption | `8.0` | `>= 0` |
| `reliability` | `float` | probability | Optional | — | Simulated baseline reliability index (`0`–`1`) | `0.95` | `0.0 < x <= 1.0` |
| `availability` | `float` | ratio | Optional | — | Simulated expected uptime ratio (`0`–`1`) | `0.98` | `0.0 < x <= 1.0` |
| `machine_age` | `integer` | `years` | Optional | — | Simulated age in years (influences wear/failure) | `5` | `>= 0` |
| `status` | `string` | — | Required | — | Initial/current operational state | `IDLE` | Enum: `IDLE`, `BUSY`, `DOWN`, `MAINTENANCE` |

### Critical Review of `machines.csv`
- **Required vs. Optional:** `machine_id`, `machine_name`, `machine_type`, `speed_factor`, `hourly_cost`, `power_kw`, and `status` are **required** for scheduling, cost/energy math, and simulation. `reliability`, `availability`, and `machine_age` are **optional** synthetic-generator/ML-realism attributes.
- **Redundancy Check:** `availability` can partially overlap with dynamic downtime generated in `machine_events.csv`; keep it strictly as a *baseline nominal parameter* for Phase 4 generation, never as a replacement for actual simulated uptime.
- **Categorical vs. Numeric:** `machine_type` and `status` are categorical; `speed_factor`, `hourly_cost`, `power_kw`, `reliability`, `availability`, and `machine_age` are numeric.
- **Normalized Table Note:** Supported process capabilities (e.g., `M01` supports Milling & Drilling) must **not** be stored as text inside `machines.csv`; in SQLite they live in `Machine_Process_Capabilities` (`09_database_schema.md`), and per-operation eligibility lives in `operation_machine_compatibility.csv`.

---

## 2. `products.csv` (Task 4)
- **Purpose:** Catalog of manufacturable product categories (`PRD001`–`PRD005`).
- **Expected Rows (V1):** `5` (`Shaft`, `Bracket`, `Gear`, `Plate`, `Housing`).
- **Data Source:** `Simulated product catalog`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `product_id` | `string` | — | Required | **PK** | Unique product identifier | `PRD001` | Pattern `^PRD[0-9]{3}$`, unique |
| `product_name` | `string` | — | Required | — | Product category name | `Shaft` | Non-empty |
| `material_id` | `string` | — | Required | **FK** → `materials.material_id` | Primary raw material | `MAT003` | Must exist in `materials.csv` |
| `complexity` | `integer` | `1–5 scale` | Required | — | Geometric/process complexity (`1` Very simple to `5` Very complex) | `3` | `1 <= x <= 5` |
| `weight_kg` | `float` | `kg` | Optional | — | Nominal unit part mass | `2.5` | `> 0` |
| `description` | `string` | — | Optional | — | Plain-English part summary | `Cylindrical power-transmission shaft` | Max 500 chars |

### Complexity Scale & Outcome Impact
- **Scale:** `1` = Very simple, `2` = Simple, `3` = Medium, `4` = Complex, `5` = Very complex.
- **Impact on Outcomes:** Higher `complexity` increases required machining passes (**longer processing time**), raises machine engagement (**higher cost & energy**), and increases tolerance sensitivity (**higher quality defect risk**), especially on worn tools.

---

## 3. `processes.csv` (Task 5)
- **Purpose:** Defines the 6 core manufacturing process types (`PRC001`–`PRC006`, mapped 1:1 from Phase 1 `P01`–`P06`).
- **Expected Rows (V1):** `6` (`Cutting`, `Turning`, `Milling`, `Drilling`, `Grinding`, `Inspection`).
- **Data Source:** `Simulated factory process catalog`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `process_id` | `string` | — | Required | **PK** | Unique process identifier | `PRC001` | Pattern `^PRC[0-9]{3}$`, unique |
| `process_name` | `string` | — | Required | — | Process name | `Cutting` | Enum: `Cutting`, `Turning`, `Milling`, `Drilling`, `Grinding`, `Inspection` |
| `process_category` | `string` | — | Required | — | Functional group (`Preparation`, `Material Removal`, `Finishing`, `Quality Assurance`) | `Preparation` | Non-empty |
| `description` | `string` | — | Optional | — | Plain-English explanation | `Cutting raw stock to blank length` | Non-empty |

- **Machine Compatibility Assumptions:** `PRC002` Turning → `M02`; `PRC003` Milling → `M01`; `PRC004` Drilling → `M01` or `M03`; `PRC005` Grinding → `M04`. `PRC001` Cutting and `PRC006` Inspection currently have no dedicated machines in `M01`–`M04` and remain open for owner sign-off (`A-03`).

---

## 4. `materials.csv` (Task 6)
- **Purpose:** Catalog of raw stock materials with simulated physical and cost attributes.
- **Expected Rows (V1):** `5–7` (covering Phase 1's `Carbon Steel`, `Aluminum`, `Alloy Steel`, `Mild Steel`, `Cast Iron`, plus optional `Stainless Steel` and `Brass`).
- **Data Source:** `Simulated material assumptions (illustrative relative properties, not calibrated handbook data)`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `material_id` | `string` | — | Required | **PK** | Unique material identifier | `MAT001` | Pattern `^MAT[0-9]{3}$`, unique |
| `material_name` | `string` | — | Required | — | Material name | `Aluminum` | Non-empty |
| `material_type` | `string` | — | Required | — | Broad material class | `Metal` | Non-empty |
| `hardness` | `float` | `HB (sim.)` | Required | — | Simulated relative hardness index (`> 0`) | `70.0` | `> 0` |
| `density` | `float` | `g/cm^3` | Optional | — | Simulated relative density | `2.7` | `> 0` |
| `unit_cost` | `float` | `INR` | Required | — | Simulated raw material cost per `unit` | `250.0` | `>= 0` |
| `unit` | `string` | — | Required | — | Cost basis unit (`kg` or `unit`) | `kg` | Enum: `kg`, `unit` |

- **Outcome Influence:** Higher `hardness` reduces allowable cutting feed rate (**increases processing time, tool wear, energy, and thermal defect risk**); `unit_cost` and `weight_kg` affect material portion of total cost if included.

---

## 5. `tools.csv` (Task 7)
- **Purpose:** Defines cutting tools/fixtures, their wear state (`condition_score`), and process compatibility.
- **Expected Rows (V1):** `6–10`.
- **Data Source:** `Simulated tool inventory`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `tool_id` | `string` | — | Required | **PK** | Unique tool identifier | `T001` | Pattern `^T[0-9]{3}$`, unique |
| `tool_name` | `string` | — | Required | — | Tool description | `Carbide End Mill` | Non-empty |
| `tool_type` | `string` | — | Required | — | Tool category (`Cutter`, `Insert`, `DrillBit`, `GrindWheel`, `Gauge`) | `Cutter` | Non-empty |
| `condition_score` | `float` | `0–1 index` | Required | — | Normalized health (`1.0` new, `0.8` good, `0.5` moderate, `0.2` poor) | `0.95` | `0.0 <= x <= 1.0` |
| `remaining_life` | `float` | `min` | Optional | — | Simulated remaining cutting minutes before replacement | `100.0` | `>= 0` |
| `compatible_process` | `string` | — | Required | **FK** → `processes.process_id` | Process ID this tool serves (normalized to `PRCxxx` instead of raw string) | `PRC003` | Must exist in `processes.csv` |

- **Tool Condition Effects:** Lower `condition_score` (worn tool) increases friction/chatter → **longer processing time**, **higher spindle power draw (energy)**, **higher surface-finish defect probability**, and **higher risk of `TOOL_FAILURE` events**. *(Schema note: `compatible_process` stores `process_id` FK `PRCxxx` rather than free-text process name to guarantee referential integrity.)*

---

## 6. `orders.csv` (Task 8)
- **Purpose:** Customer orders defining requested product, quantity, release/due windows, and priority.
- **Expected Rows (V1):** `5` (`O001`–`O005` matching Phase 1).
- **Data Source:** `Phase 1 baseline orders (synthetic)`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `order_id` | `string` | — | Required | **PK** | Unique order identifier | `O001` | Pattern `^O[0-9]{3,5}$`, unique |
| `product_id` | `string` | — | Required | **FK** → `products.product_id` | Ordered product | `PRD001` | Must exist in `products.csv` |
| `quantity` | `integer` | `units` | Required | — | Number of units in order | `20` | `> 0` |
| `release_time` | `float` | `min` | Required | — | Earliest allowed start time | `0.0` | `>= 0` |
| `due_time` | `float` | `min` | Required | — | Target delivery deadline | `480.0` | `>= release_time` |
| `priority` | `integer` | `1–5 scale` | Required | — | `1` Low, `2` Normal, `3` High, `4` Very High, `5` Urgent | `3` | `1 <= x <= 5` |
| `order_status` | `string` | — | Required | — | Execution lifecycle status | `PENDING` | Enum: `PENDING`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED` |

**Five Illustrative V1 Orders (Consistent with Phase 1):**
- `O001`: `PRD001` (Shaft), Qty `20`, Release `0`, Due `480`, Priority `3` (High), `PENDING`
- `O002`: `PRD002` (Bracket), Qty `15`, Release `30`, Due `600`, Priority `2` (Normal), `PENDING`
- `O003`: `PRD003` (Gear), Qty `10`, Release `60`, Due `720`, Priority `2` (Normal), `PENDING`
- `O004`: `PRD004` (Plate), Qty `25`, Release `0`, Due `540`, Priority `1` (Low), `PENDING`
- `O005`: `PRD005` (Housing), Qty `12`, Release `120`, Due `900`, Priority `3` (High), `PENDING`

---

## 7. `operations.csv` (Task 9)
- **Purpose:** Concrete manufacturing operations required to fulfill each order (`4–8` operations per order).
- **Expected Rows (V1):** `20–40` (`25` across `O001`–`O005` in Phase 1).
- **Data Source:** `Derived from product routings × orders (synthetic)`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `operation_id` | `string` | — | Required | **PK** | Unique order-operation ID | `O001-01` | Pattern `^O[0-9]{3,5}-[0-9]{2}$`, unique |
| `order_id` | `string` | — | Required | **FK** → `orders.order_id` | Parent customer order | `O001` | Must exist in `orders.csv` |
| `process_id` | `string` | — | Required | **FK** → `processes.process_id` | Required process type | `PRC001` | Must exist in `processes.csv` |
| `sequence_number` | `integer` | — | Required | — | Nominal step order within order (`1..N`) | `1` | `>= 1` |
| `quantity` | `integer` | `units` | Optional/Review | — | Units processed in this op *(see review below)* | `20` | `> 0` |
| `required_tool_id` | `string` | — | Optional | **FK** → `tools.tool_id` | Required tool (`NULL` if no specific tool) | `T001` | Must exist in `tools.csv` if non-null |
| `setup_time` | `float` | `min` | Required | — | Machine preparation time before cutting | `10.0` | `>= 0` |
| `batch_size` | `integer` | `units` | Optional | — | Sub-batch lot size (`<= orders.quantity`) | `20` | `> 0` |
| `operation_complexity` | `integer` | `1–5 scale` | Required | — | Step-specific complexity (e.g., gear teeth milling `5` vs. cutting `1`) | `2` | `1 <= x <= 5` |

### Critical Review & Concept Distinction
- **Field Placement Review:** `quantity` duplicates `orders.quantity` when an entire order runs as one batch (`batch_size == orders.quantity`). Keep `batch_size` if sub-batching or partial rework is modeled; otherwise treat `operations.quantity` as derived from `orders.quantity` (and enforce `quantity <= orders.quantity` in validation).
- **Three Distinct Concepts:**
  1. **Product Routing:** Reusable template recipe for a product (e.g., *a Shaft needs Cutting → Turning → Drilling → Grinding → Inspection*).
  2. **Order-Specific Operations (`operations.csv`):** Concrete work items created when an order arrives (e.g., `O001-01`..`O001-05` for Order `O001` of 20 Shafts).
  3. **Manufacturing Operations (Execution/Schedule):** Actual scheduled or executed instances of those order operations on specific machines at specific timestamps.

---

## 8. `operation_precedence.csv` (Task 10)
- **Purpose:** Directed precedence constraints (`predecessor -> successor`) defining valid execution order.
- **Expected Rows (V1):** `15–35` (`20` edges across the 25 Phase 1 operations).
- **Data Source:** `Derived from product routing dependency templates`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `predecessor_operation_id` | `string` | — | Required | **PK (comp.) / FK** → `operations.operation_id` | Must finish first | `O001-01` | Must exist; `!= successor` |
| `successor_operation_id` | `string` | — | Required | **PK (comp.) / FK** → `operations.operation_id` | Cannot start until predecessor finishes | `O001-02` | Must exist |

- **Why Separate?** Linear `sequence_number` cannot express parallel branches or merge points:
  - *Linear:* `O001-01 → O001-02 → O001-03`
  - *Branching (1 predecessor → multiple successors):* `O005-01 → O005-02` AND `O005-01 → O005-03`
  - *Join (multiple predecessors → 1 successor):* `O005-02 → O005-04` AND `O005-03 → O005-04`
- **Validation Rules:** Both IDs must exist in `operations.csv`; no self-loops; no circular dependencies (must form a **Directed Acyclic Graph — DAG**); all edges belong to valid routings.

---

## 9. `operation_machine_compatibility.csv` (Task 11)
- **Purpose:** Defines FJSP machine eligibility and compatibility scores for every `(operation, machine)` pair.
- **Expected Rows (V1):** `40–100` (each operation paired with all 4 machines, or all compatible pairs).
- **Data Source:** `Process–machine capability rules (Phase 1/2)`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `operation_id` | `string` | — | Required | **PK (comp.) / FK** → `operations.operation_id` | Target operation | `O001-03` | Must exist in `operations.csv` |
| `machine_id` | `string` | — | Required | **PK (comp.) / FK** → `machines.machine_id` | Candidate machine | `M03` | Must exist in `machines.csv` |
| `compatible` | `boolean` | — | Required | — | `true`/`false` eligibility flag | `true` | Boolean |
| `compatibility_score` | `float` | `0–1 index` | Required | — | Engineering fit (`0.0` if incompatible; `0.0 < s <= 1.0` if compatible) | `0.95` | `0.0 <= x <= 1.0` |
| `capability_level` | `integer` | `0–3 scale` | Optional | — | `0` Unsupported, `1` Secondary/Backup, `2` Standard, `3` Optimal/Dedicated | `3` | `0 <= x <= 3` |

- **Key Distinction (Do NOT Confuse):**
  - **Capability:** General process skill of a machine (e.g., `M01` can do `Drilling`).
  - **Compatibility:** Hard/semi-hard feasibility rule for a specific operation (`O001-03` can run on `M03` with `0.95` fit or `M01` with `0.75` backup fit).
  - **Predicted Processing Performance:** Dynamic ML output (`41.2 min`, `₹171`, `2.75 kWh`) estimated for a specific state—never replaced by `compatibility_score`.

---

## 10. `observations.csv` (Task 12 — Primary ML Dataset)
- **Purpose:** Flat, ML-ready observation table where each row records one completed operation execution (its pre-execution conditions and post-execution outcomes).
- **Expected Rows:** V1: `100–300` | V2: `3,000–8,000` | V3: `20,000–100,000`.
- **Data Source:** `Synthetic execution generator (Phase 4) / Factory Simulation actual logs (Phase 8+)`.

| Column Name | Data Type | Unit | Role | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `observation_id` | `string` | — | ID (Not ML feature) | **PK** | Unique observation ID | `OBS00001` | Unique |
| `operation_id` | `string` | — | ID (Not ML feature) | **FK** | Executed operation ID | `O001-02` | Valid FK |
| `scenario_id` | `string` | — | Split/Provenance Key | — | Independent scenario ID | `SC001` | Pattern `^SC[0-9]{3,5}$` |
| `process_id` | `string` | — | Decision Feature (Cat.) | **FK** | Process category (`PRC001`–`PRC006`) | `PRC002` | Valid FK |
| `machine_id` | `string` | — | Decision Feature (Cat.) | **FK** | Assigned machine | `M02` | Valid FK |
| `machine_type` | `string` | — | Decision Feature (Cat.) | — | Machine category | `Turning` | Enum |
| `product_id` | `string` | — | Decision Feature (Cat.) | **FK** | Product category | `PRD001` | Valid FK |
| `material_id` | `string` | — | Decision Feature (Cat.) | **FK** | Material category | `MAT003` | Valid FK |
| `quantity` | `integer` | `units` | Decision Feature (Num.) | — | Order quantity | `20` | `> 0` |
| `complexity` | `integer` | `1–5` | Decision Feature (Num.) | — | Product/operation complexity | `3` | `1 <= x <= 5` |
| `material_hardness` | `float` | `HB (sim.)` | Decision Feature (Num.) | — | Material hardness | `180.0` | `> 0` |
| `machine_speed_factor` | `float` | mult. | Decision Feature (Num.) | — | Machine relative speed | `1.1` | `> 0` |
| `machine_hourly_cost` | `float` | `INR/h` | Decision Feature (Num.) *(Added)* | — | Machine cost rate (needed for cost prediction!) | `450.0` | `>= 0` |
| `machine_power_kw` | `float` | `kW` | Decision Feature (Num.) *(Added)* | — | Machine power rating (needed for energy prediction!) | `7.0` | `>= 0` |
| `tool_condition` | `float` | `0–1` | Decision Feature (Num.) | — | Tool health at operation start | `0.92` | `0 <= x <= 1` |
| `machine_workload` | `float` | `0–1` | Decision Feature (Num.) | — | Machine queue load ratio at operation start | `0.45` | `0 <= x <= 1` |
| `setup_time` | `float` | `min` | Decision Feature (Num.) | — | Planned setup duration | `10.0` | `>= 0` |
| `batch_size` | `integer` | `units` | Decision Feature (Num.) | — | Lot size | `20` | `> 0` |
| `shift` | `string` | — | Decision Feature (Cat.) | — | Shift identifier (`SHIFT_1`, etc.) | `SHIFT_1` | Non-empty |
| `processing_time` | `float` | `min` | **TARGET (Reg.)** | — | Actual observed duration (post-execution) | `42.5` | `>= 0` |
| `cost` | `float` | `INR` | **TARGET (Reg.)** | — | Actual observed cost (post-execution) | `354.2` | `>= 0` |
| `energy_kwh` | `float` | `kWh` | **TARGET (Reg.)** | — | Actual observed energy (post-execution) | `5.67` | `>= 0` |
| `quality_label` | `integer` | `{0,1}` | **TARGET (Class.)** | — | `0` = Acceptable, `1` = Defective/Rework | `0` | Enum `{0, 1}` |

### Critical Review of `observations.csv`
- **Added Missing Decision-Time Features:** `machine_hourly_cost` and `machine_power_kw` were missing from the draft list even though Cost and Energy models directly depend on them.
- **Dropped Optional `temperature` (Initially):** Marked optional/deferred unless ambient/spindle temperature is explicitly simulated in Phase 4.
- **Redundancy Note:** `quantity` and `batch_size` are equal in single-batch V1 runs; `machine_type` & `machine_speed_factor` are derived from `machine_id`. For V2/V3 generalization across unseen machines/orders, drop raw `observation_id`, `operation_id`, and `scenario_id` before `.fit()`, and prefer physical machine attributes (`machine_type`, `machine_speed_factor`, `machine_hourly_cost`, `machine_power_kw`) over memorizing `machine_id`.
- **Decision-Time vs. Post-Execution Separation:** The 4 target columns (`processing_time`, `cost`, `energy_kwh`, `quality_label`) are **observed AFTER manufacturing** and must NEVER be used as raw input features for predicting another target at decision time.

---

## 11. `machine_events.csv` (Task 13)
- **Purpose:** Records dynamic disruption and recovery events across scenarios.
- **Expected Rows (V1):** `10–20` across debugging scenarios.
- **Data Source:** `Synthetic disruption generator / scripted scenarios`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `event_id` | `string` | — | Required | **PK** | Unique event ID | `E001` | Unique |
| `machine_id` | `string` | — | Conditional | **FK** → `machines.machine_id` | Target machine (`NULL` allowed for `MATERIAL_DELAY`) | `M01` | Valid FK if non-null |
| `event_type` | `string` | — | Required | — | `BREAKDOWN`, `REPAIR`, `MAINTENANCE`, `TOOL_FAILURE`, `MATERIAL_DELAY` | `BREAKDOWN` | Enum |
| `start_time` | `float` | `min` | Required | — | Timestamp event starts | `150.0` | `>= 0` |
| `duration` | `float` | `min` | Required | — | Duration of unavailability/delay | `60.0` | `>= 0` |
| `severity` | `string` | — | Required | — | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` | `HIGH` | Enum |
| `description` | `string` | — | Optional | — | Human-readable summary | `Spindle drive fault on M01` | Text |
| `scenario_id` | `string` | — | Required | — | Scenario ID (`SC001`, etc.) | `SC001` | Non-empty |

- **Factory Effects:** `BREAKDOWN` (primary scenario) forces machine status `DOWN` and blocks operations during `[start_time, start_time + duration)`; `REPAIR` restores `IDLE`; `MAINTENANCE` blocks scheduled windows; `TOOL_FAILURE` disables operations requiring a failed tool; `MATERIAL_DELAY` pushes order release/material availability forward.

---

## 12. `schedules.csv` & `schedule_operations.csv` (Task 14)

### 12a. `schedules.csv`
- **Purpose:** Tracks every generated schedule version and its lineage (`parent_schedule_id`) for baseline vs. optimization vs. disruption recovery comparisons.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `schedule_id` | `string` | — | Required | **PK** | Unique schedule ID | `SCH001` | Unique |
| `parent_schedule_id` | `string` | — | Optional | **FK** → `schedules.schedule_id` | Baseline schedule before optimization/repair (`NULL` if root) | `NULL` | Valid FK if non-null |
| `scenario_id` | `string` | — | Required | — | Scenario identifier | `SC001` | Non-empty |
| `algorithm` | `string` | — | Required | — | Solver (`FCFS`, `SPT`, `EDD`, `GA`, `NSGA2`, `FULL_RESCHEDULE`, `SELECTIVE_REPAIR`) | `FCFS` | Non-empty |
| `schedule_stage` | `string` | — | Required | — | Lifecycle role (`BASELINE`, `OPTIMIZED`, `PRE_DISRUPTION`, `POST_DISRUPTION`, `SELECTIVE_REPAIRED`, `FULL_RESCHEDULED`) | `BASELINE` | Enum |
| `schedule_version` | `integer` | — | Required | — | Sequential version number within scenario (`1, 2, ...`) | `1` | `>= 1` |
| `creation_time` | `float` | `min` | Required | — | Simulation time when schedule was created (`0` = initial) | `0.0` | `>= 0` |
| `makespan` | `float` | `min` | Required | — | Planned schedule makespan | `580.0` | `>= 0` |
| `total_tardiness` | `float` | `min` | Required | — | Planned sum of order tardiness | `120.0` | `>= 0` |
| `total_cost` | `float` | `INR` | Required | — | Planned total operating cost | `4500.0` | `>= 0` |
| `total_energy` | `float` | `kWh` | Required | — | Planned total energy | `150.0` | `>= 0` |
| `feasibility` | `boolean` | — | Required | — | Verified by independent Schedule Validator | `true` | Boolean |

### 12b. `schedule_operations.csv`
- **Purpose:** Individual operation placements inside each `schedule_id`.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `schedule_id` | `string` | — | Required | **PK (comp.) / FK** → `schedules.schedule_id` | Schedule ID | `SCH001` | Valid FK |
| `operation_id` | `string` | — | Required | **PK (comp.) / FK** → `operations.operation_id` | Operation ID | `O001-01` | Valid FK |
| `machine_id` | `string` | — | Required | **FK** → `machines.machine_id` | Assigned compatible machine | `M01` | Valid FK |
| `start_time` | `float` | `min` | Required | — | Planned start timestamp | `0.0` | `>= 0` |
| `end_time` | `float` | `min` | Required | — | Planned end timestamp | `40.0` | `>= start_time` |
| `status` | `string` | — | Required | — | `PLANNED`, `COMPLETED`, `LOCKED`, `REASSIGNED`, `SHIFTED`, `INTERRUPTED` | `PLANNED` | Enum |

---

## 13. `simulation_runs.csv` (Task 15)
- **Purpose:** Logs simulation run configurations and seeds for exact experiment reproducibility.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `simulation_id` | `string` | — | Required | **PK** | Unique simulation run ID | `SIM001` | Unique |
| `scenario_id` | `string` | — | Required | — | Scenario ID | `SC001` | Non-empty |
| `schedule_id` | `string` | — | Required | **FK** → `schedules.schedule_id` | Initial schedule executed | `SCH001` | Valid FK |
| `random_seed` | `integer` | — | Required | — | Explicit RNG seed for reproducibility | `42` | Integer |
| `data_provenance` | `string` | — | Required | — | `synthetic` or `benchmark` | `synthetic` | Enum |
| `simulation_start` | `float` | `min` | Required | — | Simulation horizon start | `0.0` | `>= 0` |
| `simulation_end` | `float` | `min` | Optional | — | Simulation completion timestamp | `595.0` | `>= simulation_start` |
| `status` | `string` | — | Required | — | `RUNNING`, `COMPLETED`, `FAILED` | `COMPLETED` | Enum |

---

## 14. `experiment_results.csv` (Task 16)
- **Purpose:** Stores standardized benchmark results comparing scheduling and rescheduling algorithms fairly.

| Column Name | Data Type | Unit | Req/Opt | PK / FK | Description | Example Value | Constraints |
|---|---|---|---|---|---|---|---|
| `experiment_id` | `string` | — | Required | **PK** | Unique experiment result ID | `EXP001` | Unique |
| `simulation_id` | `string` | — | Optional | **FK** → `simulation_runs.simulation_id` | Simulation run ID (links to seed & provenance) | `SIM001` | Valid FK if non-null |
| `scenario_id` | `string` | — | Required | — | Tested scenario ID | `SC001` | Non-empty |
| `algorithm_name` | `string` | — | Required | — | `FCFS`, `SPT`, `EDD`, `GA`, `NSGA2`, `FULL_RESCHEDULE`, `SELECTIVE_REPAIR` | `SELECTIVE_REPAIR` | Non-empty |
| `makespan` | `float` | `min` | Required | — | Actual simulated makespan | `595.0` | `>= 0` |
| `total_tardiness` | `float` | `min` | Required | — | Actual total tardiness across orders | `45.0` | `>= 0` |
| `on_time_orders` | `integer` | `count` | Required | — | Count of orders finishing `<= due_time` | `4` | `>= 0` |
| `machine_utilization` | `float` | `%` | Required | — | Mean machine busy percentage (`0`–`100`) | `74.5` | `0 <= x <= 100` |
| `total_cost` | `float` | `INR` | Required | — | Actual total production cost | `14620.0` | `>= 0` |
| `total_energy` | `float` | `kWh` | Required | — | Actual total energy consumed | `204.1` | `>= 0` |
| `schedule_stability` | `float` | `0–1 index` | Optional | — | Stability index vs. pre-disruption schedule (`1.0` = no unnecessary changes) | `0.88` | `0 <= x <= 1` |
| `recovery_time` | `float` | `sec` | Optional | — | Compute time to generate repaired schedule (for rescheduling trials) | `0.18` | `>= 0` |
| `runtime_seconds` | `float` | `sec` | Required | — | Total algorithm execution wall-clock time | `0.42` | `>= 0` |
| `feasibility` | `boolean` | — | Required | — | Independent validator pass/fail for this run | `true` | Boolean |
