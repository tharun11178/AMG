# 01 — Project Scope & Overview

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 1 — Project Scope & Factory Definition  
> **Document Purpose:** Establish the core definition, scope, initial factory scale, standardized units, high-level objectives, and Phase 1 completion criteria.

---

## 1. Project Definition

**AMG-DM (Adaptive Manufacturing Genome for Dynamic Manufacturing)** is a research-oriented, Python-based decision-support system designed for **simulated dynamic manufacturing environments**.

Think of a biological genome: it holds the blueprint of how every part of an organism connects and interacts. Similarly, the **Manufacturing Genome** in AMG-DM is a connected digital representation of a factory. Instead of storing orders, machines, processes, and schedules in separate disconnected tables, AMG-DM links:

- **Customer orders** (what needs to be made and when it is due)
- **Products** (the items being manufactured)
- **Manufacturing operations** (individual work steps required to make a product)
- **Processes** (general manufacturing capabilities such as Milling or Drilling)
- **Machines** (physical workstations with specific capabilities, costs, and power ratings)
- **Materials** (raw inputs needed to produce each product)
- **Tools** (cutting tools or fixtures needed for specific operations)
- **Operation dependencies** (the required order of steps, e.g., cutting before grinding)
- **Machine capabilities** (which machines are qualified to run which processes)
- **Production schedules** (which operation runs on which machine and at what time)
- **Manufacturing outcomes** (processing time, cost, energy usage, tardiness, and quality risk)

### Planned Future System Capabilities

Using this connected genome, the completed AMG-DM system is planned to:

1. **Understand manufacturing relationships** across orders, operations, machines, tools, and materials.
2. **Predict manufacturing outcomes** (processing time, production cost, energy consumption, and quality risk) using machine learning models.
3. **Generate feasible production schedules** that obey all factory constraints.
4. **Optimize schedules** using Genetic Algorithms (GA) and multi-objective optimization (NSGA-II).
5. **Simulate factory operations** step by step over a production horizon.
6. **Simulate disruptions** such as machine breakdowns, tool failures, and material delays.
7. **Identify affected operations** by tracing relationships in the manufacturing genome.
8. **Repair schedules intelligently** through selective rescheduling.
9. **Avoid unnecessary changes** to unaffected operations to maintain schedule stability.
10. **Explain system decisions** clearly to human planners and researchers.

> [!IMPORTANT]
> In **Phase 1**, we are only defining the project scope, factory structure, constraints, scenarios, and research goals. No ML models, schedulers, optimizers, or simulators are built yet.

---

## 2. Initial Factory Size (Phase 1 Baseline)

To keep the system easy to understand, inspect, and debug during early development, AMG-DM starts with a compact, synthetic factory configuration:

| Dimension | Initial Value | Notes |
|---|---|---|
| **Machines** | `4` | `M01` (CNC Milling), `M02` (CNC Lathe), `M03` (Drilling), `M04` (Grinding) |
| **Product Types** | `5` | Shaft, Bracket, Gear, Plate, Housing |
| **Customer Orders** | `5` | `O001` through `O005` |
| **Operations per Order** | `4–8` | Determined by each product's illustrative routing |
| **Initial Process Types** | `6` | `P01` (Cutting) through `P06` (Inspection) |
| **Simulated Shifts** | `1` | Baseline debugging horizon (see shift/horizon note in [`05_project_boundaries.md`](05_project_boundaries.md)) |
| **Data Source** | `Synthetic` | Simulated example values; no real factory data is used |

Once the architecture, genome graph, scheduler, and disruption simulator are verified on this small baseline, later phases may scale up to larger numbers of machines, orders, and shifts.

---

## 3. Standardized Units

Every dataset, prediction model, schedule, and simulation metric in AMG-DM must follow a single consistent unit system to avoid conversion bugs:

| Quantity | Standard Unit | Symbol / Abbreviation | Usage in AMG-DM |
|---|---|---|---|
| **Time** | Minutes | `min` | Release times, due dates, processing times, start/end times, breakdown durations, and makespan |
| **Cost** | Indian Rupees | `INR` (`₹`) | Machine hourly operating rates (`₹/hour`), per-operation cost (`₹`), and total production cost |
| **Energy** | Kilowatt-hours | `kWh` | Energy consumed per operation and total factory energy consumption |
| **Quantity** | Units / Products | `units` | Order batch sizes (e.g., 20 shafts) |
| **Machine Power** | Kilowatts | `kW` | Rated power draw of each machine while operating |

### Unit Consistency Formulas (Conceptual Reference for Future Phases)

Because machine operating costs are defined per hour (`₹/hour`) and machine power is defined in kilowatts (`kW`), while schedule times are measured in **minutes**, future modules will convert minutes to hours using $\frac{t_{\text{min}}}{60}$:

- **Simulated Operating Cost for an Operation:**
  $$\text{Operation Cost (INR)} = \text{Machine Hourly Cost (INR/h)} \times \frac{\text{Duration (min)}}{60}$$
- **Simulated Energy Consumption for an Operation:**
  $$\text{Operation Energy (kWh)} = \text{Machine Power (kW)} \times \frac{\text{Duration (min)}}{60}$$

*(Note: Idle power consumption, setup costs, and material/tool costs are not yet defined numerically in Phase 1 and will be specified during Phase 2/3 schema design if included.)*

---

## 4. Project Scope (What AMG-DM Covers)

At full completion (across Phases 1–15), AMG-DM will cover:

- A **simulated Flexible Job Shop (FJSP)** manufacturing environment.
- **Synthetic manufacturing dataset** design and generation, with data cleaning and validation.
- A **Manufacturing Genome (Knowledge Graph)** representing entities and dependencies.
- **Machine–operation compatibility** rules and constraints.
- **Predictive Machine Learning models** (with proper evaluation and model selection) for time, cost, energy, and quality risk.
- **Production scheduling** (baseline feasible scheduler + GA + NSGA-II multi-objective optimization).
- **Factory execution simulation** and **disruption event simulation**.
- **Graph-guided selective rescheduling** with scope expansion, benchmarked against full rescheduling.
- **Performance evaluation**, **explainability**, and an interactive **visualization dashboard**.

For what is explicitly **excluded** initially, see [`05_project_boundaries.md`](05_project_boundaries.md).

---

## 5. Optimization Objectives (Beginner-Friendly Overview)

In future scheduling and optimization phases (Phases 7, 11, 12, and 14), AMG-DM will evaluate and optimize schedules using seven objectives:

| # | Objective | Plain-English Meaning | Why It Matters |
|---|---|---|---|
| 1 | **Minimize total tardiness** | Reduce how late orders finish after their due dates. If an order finishes on or before its due date, its tardiness is `0`. | Late deliveries upset customers and cause contractual penalties. |
| 2 | **Minimize makespan** | Reduce the total elapsed time from the start of the first operation to the completion of the very last operation across all orders. | Shorter makespan means the factory finishes the entire workload faster and frees capacity sooner. |
| 3 | **Minimize production cost** | Reduce the total rupee (`₹`) cost of running machines to complete all orders. | Assigning compatible operations to lower-cost machines (when deadlines allow) saves money. |
| 4 | **Minimize energy consumption** | Reduce the total electricity (`kWh`) used across all scheduled operations. | Lower power usage reduces operating bills and environmental impact. |
| 5 | **Improve machine utilization** | Increase the percentage of available shift time that machines spend doing useful work rather than sitting idle. | Better utilization means expensive machines are used efficiently instead of waiting unnecessarily. |
| 6 | **Minimize unnecessary schedule changes** | Keep as many unaffected operations as possible at their originally planned machines and start times during rescheduling. | Constant schedule changes confuse operators, waste setup prep, and destabilize material flow. |
| 7 | **Minimize disruption recovery time** | Reduce both the time taken to compute a repaired schedule and the extra delay caused to production after a disruption occurs. | Faster recovery keeps the factory moving and limits cascading delays. |

---

## 6. Phase 1 Completion Checklist

Phase 1 is complete only when every item below is documented, consistent, and reviewed by the project owner:

- [x] Project definition and Manufacturing Genome concept documented (`01_project_scope.md`)
- [x] Initial factory size and standardized units defined (`01_project_scope.md`)
- [x] Factory type (Flexible Job Shop) and environment defined (`02_factory_definition.md`)
- [x] Initial 4 machines (`M01`–`M04`) documented with simulated assumptions (`02_factory_definition.md`)
- [x] Initial 6 manufacturing processes (`P01`–`P06`) documented with compatibility notes (`02_factory_definition.md`)
- [x] Initial 5 product categories and illustrative routings defined (`02_factory_definition.md`)
- [x] Order structure and 5 example orders (`O001`–`O005`) defined (`02_factory_definition.md`)
- [x] All 12 manufacturing constraints documented (`02_factory_definition.md`)
- [x] All 7 disruption scenarios documented (`02_factory_definition.md`)
- [x] Problem statement articulated without premature implementation claims (`03_problem_statement.md`)
- [x] Research question, hypothesis, 9-step selective rescheduling concept, and success criteria documented (`04_research_objectives.md`)
- [x] Project boundaries, limitations, assumptions register, and open decisions documented (`05_project_boundaries.md`)
- [x] Root `README.md` created with 15-phase roadmap and planned Python stack (`README.md`)
- [ ] **Project Owner Review & Approval** of open assumptions and Phase 1 deliverables before starting Phase 2
