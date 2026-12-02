# 05 — Project Boundaries, Limitations & Assumptions

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 1 — Project Scope & Factory Definition  
> **Document Purpose:** Explicitly separate what is in scope from what is excluded, document known limitations and assumptions, and list open design decisions requiring project owner approval before Phase 2.

---

## 1. Project Boundaries

### 1.1 Included in AMG-DM

The complete project (Phases 1–15) includes:

- Simulated Flexible Job Shop (`FJSP`) manufacturing environment
- Synthetic manufacturing dataset design, generation, cleaning, and validation
- Manufacturing relationship graph (**Manufacturing Genome**)
- Machine–operation compatibility rules and constraints
- Predictive Machine Learning (`ML`) models for time, cost, energy, and quality risk
- Baseline production scheduling engine
- Single-objective Genetic Algorithm (`GA`) optimization
- Multi-objective `NSGA-II` optimization
- Discrete factory execution simulation
- Disruption event simulation (led by machine breakdowns)
- Graph-guided selective rescheduling with scope expansion
- Experimental comparison against traditional full rescheduling
- Performance evaluation and schedule stability analysis
- Interactive visualization dashboard and decision explainability

### 1.2 Not Included Initially (Out of Scope)

To keep the project realistic, modular, and achievable as a final-year engineering research project, the following are **excluded** from the current roadmap (and treated only as potential future industrial extensions):

- Physical factory implementation or shop-floor hardware
- Real PLC (Programmable Logic Controller) integration or control
- Real industrial robot control
- Physical IoT sensor hardware deployment
- Real-time live shop-floor production control
- Enterprise ERP / MES system integration
- Commercial industrial deployment

---

## 2. Project Limitations

1. **Synthetic Data Dependency:** All datasets, processing times, costs, power draws, and failure events are synthetically generated. Predictive ML models will learn patterns from simulated physics/rules rather than real shop-floor telemetry.
2. **Simplified Physical Modeling:** Real-world factors such as thermal machine warm-up, variable tool wear curves, operator shift fatigue, floor-space transport congestion, and complex fixture setup matrices are simplified or omitted initially.
3. **Small Initial Factory Scale:** Phase 1 begins with `4` machines, `5` product types, `5` orders, and `6` process types. Scalability behavior on large factories (`50+` machines, `1000+` operations) must be tested separately if scaled up in later phases.
4. **Offline Simulation Environment:** Even though disruptions occur "during" simulated execution, the system operates in a controlled simulation loop rather than under hard real-time industrial deadlines.
5. **Literature Novelty Unverified in Phase 1:** Any claim regarding research novelty of *Graph-Guided Selective Rescheduling with Scope Expansion* awaits a dedicated literature review in a later phase.

---

## 3. Explicit Assumptions Register

Every assumption made in Phase 1 is documented here so nothing is hidden or silently hardcoded:

| ID | Category | Assumption | Rationale / Impact | Modifiable Later? |
|---|---|---|---|---|
| **A-01** | Machine Data | Machine hourly costs (`M01`: ₹500, `M02`: ₹450, `M03`: ₹250, `M04`: ₹350) and power ratings (`8, 7, 4, 5 kW`) are simulated illustrative figures. | Provides realistic cost/energy differentiation for optimization without needing confidential industrial data. | Yes (Phase 3) |
| **A-02** | Product Routings | The 5 product routings (`PRD01`–`PRD05`, 4–6 operations each) and materials are illustrative engineering examples. | Satisfies the `4–8` operations/order target while exercising sequential dependencies and FJSP flexibility. | Yes (Phase 3) |
| **A-03** | Process–Machine Gap (`P01`, `P06`) | Among `M01`–`M04`, `P02`→`M02`, `P03`→`M01`, `P04`→`M01`/`M03`, and `P05`→`M04` are directly supported, whereas `P01` (Cutting) and `P06` (Inspection) currently have **no dedicated machines** in `M01`–`M04`. | Highlighted explicitly rather than silently inventing machines `M05`/`M06` or hiding `P01`/`P06`. Must be resolved before Phase 2 schema design. | Yes (Approval needed) |
| **A-04** | Shift Horizon vs. Due Times | Initial factory size states `1 simulated shift` (typically `480 min` = 8 hours), while the illustrative order table includes due times up to `900 min` (`O005`). | Either the single simulated shift represents a logical horizon up to `900+ min` (extended/continuous shift), or orders due after `480 min` represent multi-shift/late-horizon targets. Needs owner clarification. | Yes (Approval needed) |
| **A-05** | Order Priorities | Illustrative priorities (`High`, `Medium`, `Normal`) were provisionally assigned to `O001`–`O005` because the example table did not specify numeric priority values. | Order schema requires a `Priority` field. Numeric vs. categorical representation will be standardized in Phase 2. | Yes (Phase 2/3) |
| **A-06** | Machine Capacity | Each machine processes at most `1` operation (for the order's batch or unit—batch policy TBD) at a time (`capacity = 1`). | Standard FJSP assumption. | Yes (Phase 2) |
| **A-07** | Cost & Energy Scope | Initially, cost and energy are calculated from active machining time (`hourly_cost * min/60` and `kW * min/60`). Idle power draw and setup/material costs are omitted unless added in Phase 2/3. | Keeps Phase 1–7 math transparent and beginner-friendly. | Yes (Phase 2/3) |
| **A-08** | ID Conventions | Provisional ID prefixes (`PRD01`–`PRD05` for products, `OP-PRDxx-n` for operations) are used to avoid colliding with `P01`–`P06` (processes). | Prevents naming ambiguity across tables and graph nodes. | Yes (Phase 2) |

---

## 4. Decisions Requiring Project Owner Approval Before Phase 2

Before starting **Phase 2 — System Architecture & Data Schema**, please review and decide on the following items:

1. **How should `P01` (Cutting) and `P06` (Inspection) be handled with respect to machines?**
   - *Option A:* Keep only `M01`–`M04` and model `P01` (Cutting) and `P06` (Inspection) as **uncapacitated pre-/post-processing stages** with simulated lead times (not competing for `M01`–`M04`).
   - *Option B:* Add two dedicated stations (`M05` — Cutting Machine, `M06` — Inspection Station) in Phase 2/3 (which changes the initial machine count from `4` to `6`).
   - *Option C:* Map `P01` and `P06` onto existing machines (e.g., rough cut/face on `M02`, basic probing on `M01`) or remove `P01`/`P06` from machine-scheduled routings.
2. **How should the `1 simulated shift` horizon align with due dates up to `900 min`?**
   - *Option A:* Treat `480 min` as `1` standard 8-hour shift and allow orders `O002` (`600`), `O003` (`720`), `O004` (`540`), `O005` (`900`) to span into overtime or a 2-shift planning window during evaluation.
   - *Option B:* Redefine the simulated shift/planning window as `0–960 min` (or adjust example due times within `0–480 min`).
3. **Batch vs. Unit Scheduling Granularity:**
   - Should an order of `Quantity = 20` (e.g., `O001` Shaft) be scheduled as **one batch operation** per routing step (e.g., `OP-PRD01-2` processes all 20 shafts continuously, with total duration scaled by quantity), or split into sub-batches? *(Scheduling one batch per routing operation keeps Phase 1's `4–8 operations per order` rule exact.)*
4. **In-Progress Operation Interruption Policy (for Machine Breakdown):**
   - When `M01` breaks down while an operation is halfway done, should the interrupted operation **resume** its remaining time after repair/reroute, or **restart** from scratch (or incur a rework penalty)?
5. **Workspace Folder Placement:**
   - The documentation currently lives at the workspace root (`README.md` and `docs/*.md`). Confirm if this root layout is preferred, or if you want everything nested inside an `AMG-DM/` subfolder.
