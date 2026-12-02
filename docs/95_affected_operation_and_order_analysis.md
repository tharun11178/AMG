# Phase 13 — Affected Operation & Order Analysis

## 1. Operation-Level Propagation Telemetry (`affected_operations.csv`)

For all 25 operations in every experiment, Phase 13 records `planned_start_time`, `baseline_actual_start`, `actual_start_time`, `baseline_actual_end`, `actual_end_time`, `start_delay`, `delay_duration`, `additional_waiting_time`, `preemption_count`, `extra_processing_delay`, `impact_type`, `impact_source`, and `trigger_event_ids`.

Under `EXP01_BREAKDOWN_PREEMPTIVE` (`M01` breaks down at `t = 125.0` min for `45.0` min on Phase 11 `SCH_GA_S42`):
- **Directly Affected (`1` op):** `O005-01` (`M01`, started `120.0`, interrupted at `125.0`, resumed at `170.0`, finished `184.31` vs baseline `139.31`, delay `+45.0 min`).
- **Indirectly Affected (`12` ops):** Downstream precedence chain of `O005` plus operations sharing queued machines (`M01`, `M04`, etc.) waiting behind delayed jobs.
- **Unaffected (`12` ops):** Unrelated operations finishing before `t = 125` or on decoupled parallel paths remain completely untouched (`delay = 0.0 min`).

---

## 2. Order-Level Delivery Impact (`affected_orders.csv`)

For every order (`O001`–`O005`), `build_affected_orders()` records `planned_completion_time`, `disrupted_completion_time`, `planned_tardiness`, `disrupted_tardiness`, `additional_delay`, `affected_operations`, `directly_affected_operations`, `indirectly_affected_operations`, and `delivery_status` (`ON_TIME_UNAFFECTED`, `DELAYED_WITHIN_DUE`, `LATE_TARDY`, or `INCOMPLETE`). Completion time is recorded strictly when all operations of that order complete cleanly.
