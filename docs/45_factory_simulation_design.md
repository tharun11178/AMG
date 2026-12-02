# 45 — Factory Simulation & Execution Environment Design

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 8 — Factory Simulation & Execution Environment  
> **Document Purpose:** Explain what factory simulation means, how it differs from Phase 7 scheduling, and how `src/simulation/` models event-driven factory execution.

---

## 1. Scheduling vs. Simulation (Beginner-Friendly Distinction)

- **Scheduling (Phase 7):** Builds a **plan on paper** before production begins—deciding which machine runs each operation and its planned `[start_time, end_time]`.
- **Simulation (Phase 8):** **Executes** that schedule inside a virtual factory over simulated time (`minutes`), stepping from event to event (`ORDER_RELEASE` → `OPERATION_START` → `OPERATION_COMPLETE` → `MACHINE_IDLE` → `ORDER_COMPLETE`), updating machine/operation/order states, and recording actual execution behavior.

In Phase 8 (normal execution without unexpected breakdowns), actual execution matches the planned Phase 7 schedule (`deviation = 0.0`). In Phase 13, when unexpected machine breakdowns and delays are injected, this execution simulator reveals exactly where reality diverges from the plan.

---

## 2. Modular Architecture (`src/simulation/`)

```text
src/simulation/
├── __init__.py
├── simulation_clock.py     # Chronological clock (minutes); forbids backward jumps
├── event_queue.py          # heapq priority queue with deterministic tie-breaking
├── machine_state.py        # IDLE / BUSY state transitions & busy/idle accumulators
├── operation_state.py      # PENDING / READY / RUNNING / COMPLETED / BLOCKED tracking
├── order_state.py          # PENDING / RELEASED / IN_PROGRESS / COMPLETED tracking
├── factory_state.py        # Central inspectable FactoryState container
├── execution_tracker.py    # Planned vs actual timing & waiting_time comparison
├── simulation_logger.py    # Concise structured lifecycle log entries
├── event_processor.py      # Event handlers & 5-condition operation eligibility gate
├── simulation_metrics.py   # Makespan, utilization, tardiness, throughput, deviations
├── simulation_report.py    # Exports Phase 3-compliant CSVs, JSON/MD reports & PNG plots
└── simulation_engine.py    # Schedule validator gate, initialization, event loop & CLI
```
