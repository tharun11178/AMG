# 48 — Factory, Machine, Operation & Order State Management

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 8 — Factory Simulation & Execution Environment  
> **Document Purpose:** Document the live state machines tracked inside [`factory_state.py`](../src/simulation/factory_state.py).

---

## 1. Machine State (`machine_state.py`)
- **States (Phase 8):** `IDLE`, `BUSY` *(breakdown/offline states reserved for Phase 13)*.
- **Tracked Fields:** `machine_id`, `current_status`, `current_operation_id`, `busy_start_time`, `busy_until`, `accumulated_busy_time`, `accumulated_idle_time`, `history`.
- **Invariants:** A machine cannot start a new operation unless `current_status == "IDLE"`; `finalize_at(horizon)` closes trailing idle time so `busy_time + idle_time == makespan` identically.

## 2. Operation State (`operation_state.py`)
- **States:** `PENDING`, `READY`, `RUNNING`, `COMPLETED`, `BLOCKED`.
- **Tracked Fields:** `operation_id`, `order_id`, `assigned_machine_id`, `planned_start_time`, `planned_end_time`, `actual_start_time`, `actual_end_time`, `processing_duration`, `ready_time`, `waiting_time`, `execution_status`.
- **Waiting Time Definition:** $\text{waiting\_time} = \max(0,\; \text{actual\_start\_time} - \text{ready\_time})$, where `ready_time` is recorded when both order release and all predecessors finish.

## 3. Order State (`order_state.py`)
- **States:** `PENDING` → `RELEASED` → `IN_PROGRESS` → `COMPLETED`.
- **Tracked Fields:** `order_id`, `release_time`, `due_time`, `total_operations`, `completed_operations`, `remaining_operations`, `order_completion_time`, `order_status`.
- **Rule:** An order transitions to `COMPLETED` only when `completed_operations == total_operations`.
