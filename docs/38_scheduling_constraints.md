# 38 — Scheduling Constraints Implemented

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 7 — Basic Flexible Job Shop Scheduling Engine  
> **Document Purpose:** Document all 6 Phase 7 scheduling constraints enforced during schedule construction and verified independently by `schedule_validator.py`.

---

## Implemented Constraints

1. **Constraint 1 — Operation Precedence (`precedence_manager.py`, `schedule_validator.py`):**  
   An operation cannot start until **all** of its predecessors in the Manufacturing Genome (`NEXT_OPERATION` DAG edges) have finished:
   $$\text{Start}(op) \ge \max_{p \in \text{Pred}(op)} \text{Finish}(p)$$
   Multi-predecessor join nodes are fully supported via `PrecedenceManager.get_ready_operations()`.

2. **Constraint 2 — Machine Capacity (`machine_selector.py`, `schedule_validator.py`):**  
   Each machine processes at most **one** operation at a time (`capacity = 1`). No two operations assigned to the same machine may overlap in time.

3. **Constraint 3 — Machine Compatibility (`CAN_RUN_ON` Genome edges):**  
   Operations are only eligible for machines marked `compatible == True` in the Manufacturing Genome (`operation_machine_compatibility.csv`). Incompatible assignments are strictly rejected.

4. **Constraint 4 — Order Release Time (`schedule_builder.py`, `schedule_validator.py`):**  
   Every operation belonging to an order must start at or after that order's `release_time`:
   $$\text{Start}(op) \ge \text{ReleaseTime}(\text{order}(op))$$

5. **Constraint 5 — Positive Processing Duration (`processing_time_estimator.py`):**  
   Every scheduled operation must have a strictly positive duration (`processing_time > 0` in minutes), retrieved from validated observations or a documented deterministic fallback.

6. **Constraint 6 — Valid & Consistent Time Intervals (`schedule_validator.py`):**  
   For every scheduled operation:
   $$\text{start\_time} \ge 0,\quad \text{end\_time} > \text{start\_time},\quad \text{end\_time} - \text{start\_time} = \text{processing\_time}$$
