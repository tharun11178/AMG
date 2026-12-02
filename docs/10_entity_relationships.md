# 10 — Entity Relationships (ER Diagram & Cardinalities)

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 2 — System Architecture & Data Schema  
> **Document Purpose:** Visualize the relational database entity relationships in Mermaid, explain 1:1, 1:N, and M:N cardinalities in beginner-friendly terms, and connect the relational schema to the Manufacturing Genome.

---

## 1. Mermaid Entity-Relationship Diagram

```mermaid
erDiagram
    MATERIALS ||--o{ PRODUCTS : "supplies_material_for"
    PRODUCTS ||--o{ ORDERS : "ordered_in"
    ORDERS ||--|{ OPERATIONS : "decomposes_into"
    PROCESSES ||--o{ OPERATIONS : "classifies"
    TOOLS ||--o{ OPERATIONS : "used_by"

    OPERATIONS ||--o{ OPERATION_PRECEDENCE : "predecessor_in"
    OPERATIONS ||--o{ OPERATION_PRECEDENCE : "successor_in"

    OPERATIONS ||--|{ OPERATION_MACHINE_COMPATIBILITY : "compatible_with"
    MACHINES ||--o{ OPERATION_MACHINE_COMPATIBILITY : "eligible_for"

    MACHINES ||--o{ MACHINE_PROCESS_CAPABILITIES : "supports"
    PROCESSES ||--o{ MACHINE_PROCESS_CAPABILITIES : "supported_by"

    MACHINES ||--o{ MACHINE_EVENTS : "experiences"

    OPERATIONS ||--o{ OBSERVATIONS : "recorded_in"
    MACHINES ||--o{ OBSERVATIONS : "executes_in"

    SCHEDULES ||--o{ SCHEDULES : "parent_of"
    SCHEDULES ||--|{ SCHEDULE_OPERATIONS : "contains"
    OPERATIONS ||--o{ SCHEDULE_OPERATIONS : "scheduled_as"
    MACHINES ||--o{ SCHEDULE_OPERATIONS : "assigned_in"

    SCHEDULES ||--o{ SIMULATION_RUNS : "executed_in"
    SIMULATION_RUNS ||--o{ EXPERIMENT_RESULTS : "produces"
    SCHEDULES ||--o{ EXPERIMENT_RESULTS : "evaluated_as"
```

---

## 2. Relationship Cardinalities Explained

In relational databases, **cardinality** describes how many rows in Table A can link to rows in Table B.

### 2.1 One-to-One (`1:1`) Relationships

A `1:1` relationship means one record in Table A corresponds to at most one record in Table B (or vice versa).

- **Example in AMG-DM:** In a *single-algorithm* run, one `Simulation_Runs` record evaluating one specific `Schedules` version can have a `1:1` outcome when evaluating a single baseline schedule (`Simulation_Runs` → `Experiment_Results` for a single method). *(In practice, because we compare Selective Repair vs. Full Rescheduling inside the same disruption simulation scenario, `Simulation_Runs` → `Experiment_Results` is modeled as `1:N`, while `(simulation_id, evaluated_schedule_id, algorithm_name)` uniquely identifies each `1:1` experimental measurement).*
- **Optional `1:1` Link:** `Schedules.parent_schedule_id` forms a `1:1` (or `1:N` tree) lineage pointer from a repaired schedule back to its immediate parent schedule.

### 2.2 One-to-Many (`1:N`) Relationships

A `1:N` relationship means one "parent" row can link to many "child" rows, while each child row points back to exactly one parent.

| Relationship | Cardinality | Plain-English Meaning in AMG-DM |
|---|---|---|
| `Materials` → `Products` | `1:N` | One material (e.g., `Carbon Steel`) may be used by multiple products, while each product has one primary material. |
| `Products` → `Orders` | `1:N` | One product type (e.g., `PRD01` Shaft) can appear in many customer orders over time; each order is for one product. |
| `Orders` → `Operations` | `1:N` | One order (`O001`) decomposes into `4–8` sequential operations (`OP-O001-1`..`5`); each operation belongs to one order. |
| `Processes` → `Operations` | `1:N` | One process (`P04` Drilling) classifies many operations across different orders; each operation requires one process. |
| `Tools` → `Operations` | `1:N` | One cutting tool (`TL03`) can be required by many operations; each operation specifies one primary tool. |
| `Machines` → `Machine_Events` | `1:N` | One machine (`M01`) can experience multiple breakdown/repair events over time; a machine event targets at most one machine. |
| `Operations` → `Observations` | `1:N` | One operation definition/instance can be observed across multiple simulation scenarios or runs. |
| `Machines` → `Observations` | `1:N` | One machine produces many historical execution observations. |
| `Schedules` → `Schedule_Operations` | `1:N` | One schedule version (`SCH-001`) contains many scheduled operation assignments (`Schedule_Operations`). |
| `Simulation_Runs` → `Experiment_Results` | `1:N` | One simulation run (e.g., `M01` breakdown scenario with seed `42`) can log comparative results for both `selective_repair` and `full_reschedule`. |

### 2.3 Many-to-Many (`M:N`) Relationships (Solved with Junction Tables)

Relational databases like SQLite cannot directly store an `M:N` link in a single column without repeating values or JSON strings. Instead, we place a **junction (bridge) table** in the middle that splits one `M:N` relationship into two `1:N` relationships:

1. **Operations ↔ Machines (`Operation_Machine_Compatibility`):**
   - *Why `M:N`?* Because AMG-DM is a **Flexible Job Shop (`FJSP`)**: one operation (like Drilling `OP-O001-3`) can run on multiple machines (`M01` or `M03`), and one machine (`M01`) can execute many different operations.
   - *Junction Table:* `Operation_Machine_Compatibility` stores `(operation_id, machine_id)` pairs plus `supported_flag` and `compatibility_score`.

2. **Machines ↔ Processes (`Machine_Process_Capabilities`):**
   - *Why `M:N`?* One machine (`M01`) supports multiple processes (`P03` Milling and `P04` Drilling), and one process (`P04` Drilling) is supported by multiple machines (`M01` and `M03`).
   - *Junction Table:* `Machine_Process_Capabilities` normalizes this without messy comma-separated capability strings.

3. **Operations ↔ Operations (`Operation_Precedence`):**
   - *Why `M:N` self-relationship?* One operation can precede one or more successor operations (e.g., branching assembly/parallel steps), and an operation could depend on one or more predecessors (join steps).
   - *Junction Table:* `Operation_Precedence(predecessor_op_id, successor_op_id)` models an arbitrary Directed Acyclic Graph (DAG) of dependencies—so complex non-linear routings work with zero schema changes.

---

## 3. Mapping SQLite Tables to the Manufacturing Genome

In Phase 6, the **Genome Builder** transforms these SQLite tables directly into the `NetworkX` graph:

- **Entity Tables → Graph Nodes:** `Orders`, `Products`, `Operations`, `Processes`, `Machines`, `Materials`, `Tools`, `Schedules`, `Machine_Events`.
- **Foreign Keys & Junction Tables → Graph Edges:**
  - `Orders.product_id` → `ORDER_CONTAINS_PRODUCT`
  - `Operations.order_id` → `ORDER_HAS_OPERATION`
  - `Operation_Precedence` → `OPERATION_PRECEDES_OPERATION`
  - `Operations.process_id` → `OPERATION_REQUIRES_PROCESS`
  - `Operations.required_tool_id` → `OPERATION_REQUIRES_TOOL`
  - `Machine_Process_Capabilities` → `MACHINE_SUPPORTS_PROCESS`
  - `Operation_Machine_Compatibility` → `OPERATION_COMPATIBLE_WITH_MACHINE`
  - `Schedule_Operations` → `OPERATION_ASSIGNED_TO_MACHINE` & `SCHEDULE_CONTAINS_OPERATION`
  - `Machine_Events.machine_id` → `MACHINE_AFFECTED_BY_EVENT`
