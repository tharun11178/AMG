# Phase 13 — Disruption Simulation & Detection System Design

## 1. Objective in AMG-DM

Phases 7, 11, and 12 built static baseline and evolutionary schedules assuming machines operate uninterruptedly. **Phase 13** introduces dynamic runtime disruptions over **Phase 8's discrete-event architecture**, detecting affected operations/orders and quantifying scheduling, utilization, cost, and energy impacts **without yet performing schedule repair or rescheduling** (reserved strictly for **Phase 14**).

---

## 2. Implemented vs. Deferred Disruption Types

| Disruption Type | Implementation Status | Representation & Simulation Semantics |
| :--- | :---: | :--- |
| **`MACHINE_BREAKDOWN`** | **Fully Implemented** | Forces machine `OFFLINE` (or queued under `NON_PREEMPTIVE`), interrupts/resumes/restarts active ops per configured policy, transitions `OFFLINE -> RECOVERING -> IDLE`. |
| **`MACHINE_DOWNTIME`** | **Fully Implemented** | Unexpected machine unavailability window `[start_time, start_time + duration]`; blocks queued ops & applies interruption policy. |
| **`MAINTENANCE`** | **Fully Implemented** | Planned/unplanned maintenance outage moving machine into `MAINTENANCE -> RECOVERING -> IDLE`. |
| **`PROCESSING_DELAY`** | **Fully Implemented** | Adds explicit `+delay_minutes` to active or queued operation duration, updating completion events cleanly and propagating downstream delays. |
| **`MATERIAL_SHORTAGE`** | **Deferred** (Dependency lookup supported) | V1 lacks raw-material stock quantities, replenishment lead times, and buffer depletion tables; execution raises `DeferredDisruptionSupportError`. |
| **`TOOL_FAILURE`** | **Deferred** (Dependency lookup supported) | V1 `tools.csv` lacks spare tool stock inventories and tool-changeout latency tables; execution raises `DeferredDisruptionSupportError`. |

---

## 3. Architecture (`src/disruptions/`)

- `disruption_config.py`, `disruption_event.py` — Validated settings & standardized event model compatible with Phase 3 `machine_events_schema.json`.
- `machine_breakdown.py`, `machine_downtime.py`, `maintenance_event.py`, `processing_delay.py`, `material_shortage.py`, `tool_failure.py`.
- `disruption_generator.py` — Manual dict specs + reproducible seeded synthetic generator (`synthetic_random`).
- `disruption_scheduler.py` — Loads Phase 11 GA, Phase 12 NSGA-II Pareto, or Phase 7 FCFS schedules; provides `DisruptableMachineState` and `DisruptionEventQueue`.
- `disruption_engine.py`, `disruption_detector.py`, `affected_operation_tracker.py`, `affected_order_tracker.py`, `impact_analyzer.py`, `disruption_report.py`.
