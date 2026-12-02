# Phase 13 — Extended Machine State Transitions

Implemented by `DisruptableMachineState(MachineState)` in [disruption_scheduler.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/disruptions/disruption_scheduler.py).

---

## 1. Valid Machine States & Transitions (`VALID_MACHINE_TRANSITIONS`)

- **States:** `IDLE`, `BUSY`, `OFFLINE`, `MAINTENANCE`, `RECOVERING`
- **Allowed Transitions:**
  - `IDLE` $\to$ `BUSY`, `OFFLINE`, `MAINTENANCE`
  - `BUSY` $\to$ `IDLE`, `OFFLINE`, `MAINTENANCE`
  - `OFFLINE` $\to$ `RECOVERING`, `IDLE`
  - `MAINTENANCE` $\to$ `RECOVERING`, `IDLE`
  - `RECOVERING` $\to$ `IDLE`, `OFFLINE`

Every state transition updates exact duration accumulators (`accumulated_idle_time`, `accumulated_busy_time`, `accumulated_downtime`, `accumulated_maintenance_time`, `accumulated_recovery_time`) and appends an auditable entry to `disrupted_machine_state_history.csv`. Contradictory transitions (e.g., `OFFLINE -> BUSY` directly without recovering) raise `InvalidMachineTransitionError`.

- **Example Breakdown Cycle:** `IDLE -> BUSY` (job starts) $\to$ `OFFLINE` (`85%` of outage window via `recovery_prep_ratio = 0.15`) $\to$ `RECOVERING` (`15%` prep window) $\to$ `IDLE` $\to$ `BUSY` (job resumes).
