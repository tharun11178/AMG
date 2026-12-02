# 02 — Factory Definition

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 1 — Project Scope & Factory Definition  
> **Document Purpose:** Define the simulated Flexible Job Shop factory, initial machines, manufacturing processes, product types and illustrative routings, customer order structure, constraints, and disruption scenarios.

> [!WARNING]
> All machine costs, power ratings, product routings, and order figures in this document are **simulated illustrative examples (assumptions)** created for debugging and academic research. They are **not** real industrial data or verified process plans, and they can be adjusted in later phases.

---

## 1. Factory Type & Environment

### 1.1 Factory Type: Flexible Job Shop (FJSP)

AMG-DM simulates a **Flexible Job Shop Manufacturing Factory (FJSP)**.

In a **classical Job Shop**, each operation of a product can only run on one fixed machine. In contrast, in a **Flexible Job Shop**, at least some operations have **machine flexibility**—meaning they can be performed by **more than one compatible machine** (potentially with different speeds, costs, or energy usage).

For example:

| Operation / Process | Possible Compatible Machines |
|---|---|
| Milling (`P03`) | CNC Milling Machine (`M01`) |
| Drilling (`P04`) | CNC Milling Machine (`M01`) **or** Drilling Machine (`M03`) |
| Grinding (`P05`) | Grinding Machine (`M04`) |
| Turning (`P02`) | CNC Lathe (`M02`) |

Because an operation like **Drilling** can run on either `M01` or `M03`, the future scheduler must solve **two coupled decisions** simultaneously:

1. **Routing decision (Machine Selection):** Which compatible machine should perform each operation?
2. **Sequencing & Timing decision (Scheduling):** In what order and at what start/end times should operations run on each machine?

### 1.2 Factory Environment

The Phase 1 baseline factory environment is:

- **Simulated & Synthetic:** Runs entirely in software using synthetic data (no physical sensors, PLCs, or live factory feeds).
- **Discrete Time Horizon:** Measured continuously in **minutes** starting from `t = 0`.
- **Single-Shift Baseline:** Configured initially for **1 simulated shift** for easy inspection and debugging (see [`05_project_boundaries.md`](05_project_boundaries.md) regarding the 480-minute standard shift vs. example due times up to 900 minutes).
- **Small Scale:** 4 machines, 6 process types, 5 product types, 5 customer orders, and 4–8 operations per order.

---

## 2. Initial Machines (`M01`–`M04`)

> [!NOTE]
> The values below are **simulated assumptions** for initial modeling and can be modified in Phase 3 dataset design.

| Machine ID | Machine Name | Machine Type | Capabilities | Simulated Hourly Operating Cost (INR/h) | Simulated Power Consumption (kW) |
|---|---|---|---|---:|---:|
| **`M01`** | CNC Milling Machine | CNC Milling | Milling, drilling | ₹500 | 8 kW |
| **`M02`** | CNC Lathe | CNC Lathe | Turning, facing | ₹450 | 7 kW |
| **`M03`** | Drilling Machine | Drilling | Drilling, hole processing | ₹250 | 4 kW |
| **`M04`** | Grinding Machine | Grinding | Grinding, finishing | ₹350 | 5 kW |

### Machine Profiles

- **`M01` — CNC Milling Machine:** High-versatility, higher-cost machine capable of both **Milling** and **Drilling**. Useful when `M03` is busy or broken down, though at higher hourly cost (₹500/h) and power (8 kW).
- **`M02` — CNC Lathe:** Rotational machining center dedicated to **Turning** and **Facing** cylindrical parts such as shafts and gear blanks.
- **`M03` — Drilling Machine:** Dedicated, lower-cost (₹250/h), lower-power (4 kW) machine for **Drilling** and **Hole Processing**. Ideal for cost/energy efficiency when available.
- **`M04` — Grinding Machine:** Precision finishing machine used for **Grinding** and **Surface Finishing** to achieve tight tolerances.

---

## 3. Manufacturing Processes (`P01`–`P06`)

| Process ID | Process Name | Plain-English Description | Compatible Machine Type(s) | Compatible Initial Machine(s) |
|---|---|---|---|---|
| **`P01`** | **Cutting** | Separating raw stock (bar, plate, or block) into rough workpiece blanks of required size. | Sawing / Cutting Machine *(or provisional rough-prep station — see note below)* | *None dedicated in `M01`–`M04` (see assumption note)* |
| **`P02`** | **Turning** | Rotating the workpiece on a spindle while a cutting tool shapes cylindrical diameters, grooves, or faces. | CNC Lathe | `M02` |
| **`P03`** | **Milling** | Using a rotating multi-point cutter to remove material and create flat surfaces, slots, pockets, or contours. | CNC Milling | `M01` |
| **`P04`** | **Drilling** | Creating or enlarging round holes (and basic hole processing) in a workpiece. | CNC Milling, Drilling | `M01`, `M03` |
| **`P05`** | **Grinding** | Abrasive finishing process to achieve smooth surfaces and tight dimensional accuracy. | Grinding | `M04` |
| **`P06`** | **Inspection** | Measuring dimensions, tolerances, and visual surface quality before releasing the part. | Quality Inspection Station / Manual CMM *(see note below)* | *None dedicated in `M01`–`M04` (see assumption note)* |

> [!IMPORTANT]
> **Machine Coverage Assumption for `P01` (Cutting) and `P06` (Inspection):**  
> The initial 4-machine list (`M01`–`M04`) covers `P02` (`M02`), `P03` (`M01`), `P04` (`M01`, `M03`), and `P05` (`M04`), but does **not** include a dedicated Cutting machine or Inspection station. Before Phase 2 schema design, the project owner must confirm whether `P01` and `P06` should be modeled as:
> 1. Uncapacitated/external pre-processing and post-processing steps (with fixed lead times),
> 2. Assigned to existing machines (e.g., rough facing on `M02`), or
> 3. Supported by adding a dedicated Cutting station and Inspection station in Phase 2/3.  
> *(See [`05_project_boundaries.md`](05_project_boundaries.md) for open decisions.)*

---

## 4. Product Types & Illustrative Manufacturing Routings

Five product categories are defined for Phase 1. Provisional Product IDs (`PRD01`–`PRD05`) are used here so they do not collide with Process IDs (`P01`–`P06`).

> [!NOTE]
> All product materials, complexity levels, and operation sequences below are **simulated manufacturing examples** designed to fit the 4–8 operations-per-order range, not verified industrial process plans.

### Summary Table of Products

| Product ID | Product Name | Material (Simulated) | Complexity Level | # of Operations |
|---|---|---|---|---:|
| **`PRD01`** | Shaft | Carbon Steel | Medium | 5 |
| **`PRD02`** | Bracket | Aluminum Alloy | Low–Medium | 4 |
| **`PRD03`** | Gear | Alloy Steel | High | 6 |
| **`PRD04`** | Plate | Mild Steel | Low | 4 |
| **`PRD05`** | Housing | Cast Iron | High | 6 |

---

### 4.1 `PRD01` — Shaft
- **Description:** Cylindrical power-transmission component requiring turning, stepped features, cross-holes, and precision grinding.
- **Material:** Carbon Steel *(simulated)*
- **Complexity Level:** Medium
- **Required Operations & Illustrative Sequence (5 operations):**

| Seq | Operation ID | Process | Operation Description | Compatible Machine Type(s) | Initial Machine(s) |
|---:|---|---|---|---|---|
| 1 | `OP-PRD01-1` | `P01` Cutting | Cut steel bar stock to rough length | Cutting Station *(provisional)* | *Provisional* |
| 2 | `OP-PRD01-2` | `P02` Turning | Rough and finish turn stepped shaft diameters | CNC Lathe | `M02` |
| 3 | `OP-PRD01-3` | `P04` Drilling | Drill axial/mounting pinhole | CNC Milling, Drilling | `M01`, `M03` |
| 4 | `OP-PRD01-4` | `P05` Grinding | Precision cylindrical grinding of bearing journals | Grinding | `M04` |
| 5 | `OP-PRD01-5` | `P06` Inspection | Dimensional and runout inspection | Inspection Station *(provisional)* | *Provisional* |

### 4.2 `PRD02` — Bracket
- **Description:** Structural mounting part with milled flat faces and fastener holes.
- **Material:** Aluminum Alloy *(simulated)*
- **Complexity Level:** Low–Medium
- **Required Operations & Illustrative Sequence (4 operations):**

| Seq | Operation ID | Process | Operation Description | Compatible Machine Type(s) | Initial Machine(s) |
|---:|---|---|---|---|---|
| 1 | `OP-PRD02-1` | `P01` Cutting | Cut aluminum stock to block dimensions | Cutting Station *(provisional)* | *Provisional* |
| 2 | `OP-PRD02-2` | `P03` Milling | Mill mounting faces, slots, and profile | CNC Milling | `M01` |
| 3 | `OP-PRD02-3` | `P04` Drilling | Drill mounting bolt holes | CNC Milling, Drilling | `M01`, `M03` |
| 4 | `OP-PRD02-4` | `P06` Inspection | Check hole spacing and flatness | Inspection Station *(provisional)* | *Provisional* |

### 4.3 `PRD03` — Gear
- **Description:** Precision mechanical gear requiring blank turning, pocket/profile milling, bore drilling, and surface grinding.
- **Material:** Alloy Steel *(simulated)*
- **Complexity Level:** High
- **Required Operations & Illustrative Sequence (6 operations):**

| Seq | Operation ID | Process | Operation Description | Compatible Machine Type(s) | Initial Machine(s) |
|---:|---|---|---|---|---|
| 1 | `OP-PRD03-1` | `P01` Cutting | Cut alloy steel billet for gear blank | Cutting Station *(provisional)* | *Provisional* |
| 2 | `OP-PRD03-2` | `P02` Turning | Turn gear blank outer diameter and faces | CNC Lathe | `M02` |
| 3 | `OP-PRD03-3` | `P04` Drilling | Drill center bore and lightening holes | CNC Milling, Drilling | `M01`, `M03` |
| 4 | `OP-PRD03-4` | `P03` Milling | Mill keyway and tooth/profile features *(simulated)* | CNC Milling | `M01` |
| 5 | `OP-PRD03-5` | `P05` Grinding | Finish grind gear faces and bore surface | Grinding | `M04` |
| 6 | `OP-PRD03-6` | `P06` Inspection | Inspect tooth profile, bore tolerance, and finish | Inspection Station *(provisional)* | *Provisional* |

### 4.4 `PRD04` — Plate
- **Description:** Flat base or cover plate requiring cutting, face milling, hole drilling, and surface grinding.
- **Material:** Mild Steel *(simulated)*
- **Complexity Level:** Low
- **Required Operations & Illustrative Sequence (4 operations):**

| Seq | Operation ID | Process | Operation Description | Compatible Machine Type(s) | Initial Machine(s) |
|---:|---|---|---|---|---|
| 1 | `OP-PRD04-1` | `P01` Cutting | Cut mild steel sheet/plate to size | Cutting Station *(provisional)* | *Provisional* |
| 2 | `OP-PRD04-2` | `P03` Milling | Mill top/bottom faces and edge chamfers | CNC Milling | `M01` |
| 3 | `OP-PRD04-3` | `P04` Drilling | Drill mounting hole pattern | CNC Milling, Drilling | `M01`, `M03` |
| 4 | `OP-PRD04-4` | `P06` Inspection | Inspect thickness and hole alignment | Inspection Station *(provisional)* | *Provisional* |

### 4.5 `PRD05` — Housing
- **Description:** Complex enclosure component requiring roughing, multi-face milling, precision boring/drilling, and mating-surface grinding.
- **Material:** Cast Iron *(simulated)*
- **Complexity Level:** High
- **Required Operations & Illustrative Sequence (6 operations):**

| Seq | Operation ID | Process | Operation Description | Compatible Machine Type(s) | Initial Machine(s) |
|---:|---|---|---|---|---|
| 1 | `OP-PRD05-1` | `P01` Cutting | Trim/prepare raw cast iron stock | Cutting Station *(provisional)* | *Provisional* |
| 2 | `OP-PRD05-2` | `P03` Milling | Mill main casing cavities and flange faces | CNC Milling | `M01` |
| 3 | `OP-PRD05-3` | `P02` Turning | Turn cylindrical bearing seat / collar | CNC Lathe | `M02` |
| 4 | `OP-PRD05-4` | `P04` Drilling | Drill flange bolt holes and lubrication ports | CNC Milling, Drilling | `M01`, `M03` |
| 5 | `OP-PRD05-5` | `P05` Grinding | Grind precision sealing and mating faces | Grinding | `M04` |
| 6 | `OP-PRD05-6` | `P06` Inspection | Final dimensional and sealing-surface inspection | Inspection Station *(provisional)* | *Provisional* |

---

## 5. Order Definition & Example Orders (`O001`–`O005`)

### 5.1 Order Data Fields

Each customer order in AMG-DM consists of six core attributes:

| Field | Type / Unit | Meaning |
|---|---|---|
| **`Order ID`** | String | Unique identifier for the customer order (e.g., `O001`). |
| **`Product ID`** | String | Reference to the product type being ordered (`PRD01`–`PRD05`). |
| **`Quantity`** | Integer (`units`) | Number of product units requested in this order batch. |
| **`Release Time`** | Numeric (`min`) | Earliest simulation time (in minutes from `t = 0`) when the order is available to start production. |
| **`Due Date`** (`Due Time`) | Numeric (`min`) | Target completion deadline (in minutes from `t = 0`) before tardiness begins to accumulate. |
| **`Priority`** | Categorical / Numeric | Relative urgency weight of the order (e.g., `Normal`, `Medium`, `High`) used in tie-breaking or weighted tardiness. |

### 5.2 Initial Five Example Orders

> [!NOTE]
> Order quantities, release times, due times, and priorities are illustrative synthetic values. Priority values below are assigned as provisional examples.

| Order ID | Product ID | Product Name | Quantity (`units`) | Release Time (`min`) | Due Time (`min`) | Priority *(illustrative)* |
|---|---|---|---:|---:|---:|---|
| **`O001`** | `PRD01` | Shaft | 20 | 0 | 480 | High |
| **`O002`** | `PRD02` | Bracket | 15 | 30 | 600 | Medium |
| **`O003`** | `PRD03` | Gear | 10 | 60 | 720 | Medium |
| **`O004`** | `PRD04` | Plate | 25 | 0 | 540 | Normal |
| **`O005`** | `PRD05` | Housing | 12 | 120 | 900 | High |

---

## 6. Manufacturing Constraints (Documented for Future Implementation)

The future scheduling, optimization, simulation, and rescheduling engines must strictly satisfy all 12 constraints below:

1. **Operation Precedence:** Within an order, an operation cannot start until all of its predecessor operations in the routing have finished (e.g., `OP-PRD01-2` must finish before `OP-PRD01-3`).
2. **Machine Availability:** Operations can only be scheduled during time windows when the assigned machine is active and available.
3. **Machine–Operation Compatibility:** Each operation can only be assigned to a machine whose capabilities support the operation's required process.
4. **No Simultaneous Processing (Machine Capacity = 1):** A single machine cannot process more than one operation at the same time (no overlapping intervals on the same machine).
5. **Order Release Time Respect:** No operation belonging to an order can begin before that order's `Release Time`.
6. **Routing Adherence:** Every order must follow the exact required sequence of operations defined by its product's manufacturing routing.
7. **Nonnegative Processing Time:** Every operation's processing duration must be greater than or equal to zero (`>= 0`; typically strictly positive for active machining steps).
8. **Disruption Unavailability:** When a machine experiences a breakdown or maintenance event, it becomes unavailable for the disruption interval and cannot execute operations during that time.
9. **No Incompatible Assignment:** Operations must never be placed on incompatible machines (even during emergency rescheduling).
10. **Completed Operations Are Immutable:** Operations that have already finished before the disruption time (`end_time <= t_disruption`) must **not** be altered or rescheduled. *(In-progress operations at `t_disruption` require an explicit interruption policy—e.g., pause/resume vs. restart—to be defined in Phase 2/13.)*
11. **Material Availability:** An operation cannot begin until the required raw materials (or upstream components) for that order have arrived and are available.
12. **Delivery Deadlines (Due Dates):** Every order has a target `Due Date`; finishing past the due date incurs tardiness (and may be penalized in optimization or flagged as a SLA violation).

---

## 7. Disruption Scenarios

The future factory simulator (Phase 13) and rescheduling engine (Phase 14) will support seven disruption scenarios. **Machine Breakdown** is designated as the **primary initial disruption scenario** for baseline testing and research validation.

| # | Scenario | What Happens | What Information Changes | Affected Manufacturing Relationships | Why Rescheduling May Be Necessary |
|---|---|---|---|---|---|
| **1** | **Machine Breakdown** *(Primary Initial Scenario)* | A machine unexpectedly fails mid-operation or while idle and becomes unusable for a repair duration. | Machine status (`Available` → `Down`), machine unavailable time window, and interruption status of the currently running operation. | Machine → Scheduled Operations; Interrupted Operation → Downstream Precedence Operations; Alternative Machine Capabilities. | The interrupted operation and queued operations on that machine cannot run as planned and must wait for repair or move to compatible alternative machines. |
| **2** | **Machine Repair** | A broken machine is repaired (either earlier, on time, or later than initially estimated) and returns to service. | Machine status (`Down` → `Available`), actual recovery timestamp `t_repair`. | Machine → Remaining Waiting Operations; Backup Machine Load Balancing. | If repair finishes later than estimated, waiting operations are further delayed; if earlier, operations can potentially be pulled forward or rebalanced. |
| **3** | **Material Delivery Delay** | Raw stock or required material for one or more orders arrives later than the planned release time. | Material availability timestamp, effective earliest start time of the dependent order's first operation. | Material → Order → First Operation → Downstream Routing Chain → Machine Time Slots. | Operations waiting on delayed material cannot start on time, leaving scheduled machine slots empty and risking cascading downstream delays. |
| **4** | **Urgent Order Arrival** | A new high-priority customer order arrives unexpectedly after the initial schedule has already begun executing. | Active order list, total workload, priority weights, new due date constraint. | New Order → Operations → Compatible Machines → Existing Queued Operations. | Inserting the urgent order onto busy machines may require shifting lower-priority future operations without disturbing unaffected work. |
| **5** | **Processing-Time Delay** | An operation takes longer than originally predicted/estimated (e.g., harder material batch or slower feed rate). | Actual/updated operation duration and completion time on the assigned machine. | Delayed Operation → Subsequent Operations on Same Machine AND Downstream Operations of Same Order. | A longer operation pushes back its own order's next steps and delays every later operation queued on that same machine. |
| **6** | **Quality Failure and Rework** | An inspection or machining check detects a defective part/batch, requiring rework operations or re-execution of prior steps. | Operation outcome (`Pass` → `Fail`), addition of rework operation(s) or repeat of failed step, material/quantity state. | Quality Outcome → Rework Operation → Precedence Graph → Machine Capacity. | Extra unscheduled operations must be inserted into machine timelines, potentially delaying later jobs. |
| **7** | **Tool Failure** | A cutting tool breaks or wears out prematurely, halting operations that require that specific tool until replaced. | Tool status (`Available` → `Unavailable`), tool replacement duration, operations blocked on that tool. | Tool → Operations Requiring Tool → Assigned Machines → Downstream Order Steps. | Even if the machine itself is healthy, operations needing the broken tool cannot proceed until tool replacement or re-routing occurs. |
