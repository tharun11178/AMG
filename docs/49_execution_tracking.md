# 49 — Execution Tracking & Simulation Logging

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 8 — Factory Simulation & Execution Environment  
> **Document Purpose:** Document how planned vs. actual execution (`execution_tracker.py`) and structured logs (`simulation_logger.py`) work.

---

## 1. Planned vs. Actual Execution Tracking (`operation_execution.csv`)

For every scheduled operation, `collect_execution_records()` records:
- `planned_start`, `actual_start`, `start_deviation = actual_start - planned_start`
- `planned_completion`, `actual_completion`, `completion_deviation = actual_completion - planned_completion`
- `processing_duration = actual_completion - actual_start`
- `waiting_time = actual_start - ready_time`
- `assigned_machine_id`, `execution_status` (`COMPLETED`)

In Phase 8 normal execution (no breakdowns or delays), `start_deviation = 0.0` and `completion_deviation = 0.0` across all 25 operations—confirming that the simulator executes Phase 7 schedules faithfully. In Phase 13, when machine breakdowns occur, these deviation columns directly quantify disruption impact.

## 2. Structured Simulation Logging (`simulation_events.csv`)

`SimulationLogger` emits concise lifecycle entries with `timestamp`, `event_type`, `simulation_id`, `machine_id`, `operation_id`, `order_id`, `description`, and `state_changes`:
- `SIMULATION_STARTED`
- `ORDER_RELEASED`
- `OPERATION_STARTED`
- `OPERATION_COMPLETED`
- `MACHINE_IDLE`
- `ORDER_COMPLETED`
- `SIMULATION_COMPLETED`
