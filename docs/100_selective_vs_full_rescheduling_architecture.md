# 100 — Selective vs Full Rescheduling Architecture

## 1. Architectural Parity Requirements
To guarantee an unbiased scientific comparison, both strategies share identical inputs and verification:
- **Pre-Disruption Schedule**: Same Phase 11 (`SCH_GA_S42`) or Phase 12 (`NSGA2_v1_S404_PF01`) schedule.
- **Processing Time Model**: Same Phase 10 selected ML duration estimator (`UnifiedDurationEstimator`, `ml_selected`).
- **Physical Constraints**: Same machine outage blocks `[event_start_time, recovery_time]`, release times, Genome `REL_NEXT_OPERATION` precedence DAG, Genome `REL_CAN_RUN_ON` machine compatibility, and interruption policies (`PREEMPTIVE_RESUME`, `NON_PREEMPTIVE`, `RESTART`).
- **Causal Reactive Triggering**: Multi-timestamp disruptions are triggered chronologically as reactive waves `(w_time, w_events)` so neither method cheats by seeing future unexpected breakdowns before they happen.

## 2. Structural Differences

| Dimension | Traditional Full Rescheduling | Graph-Guided Selective Repair |
|---|---|---|
| Immutable Set | `COMPLETED` + `IN_PROGRESS_UNAFFECTED` | `COMPLETED` + `IN_PROGRESS_UNAFFECTED` |
| Frozen Unfinished Set | None (`0` frozen) | Unaffected unfinished ops (`frozen_ops`) unless conflict-expanded |
| Search Space | All movable unfinished ops | Initial Genome impact + conflict-expanded repair set |
| Stability Penalty | `0.0` (pure Makespan + Tardiness) | Structural frozen lock + `change_penalty_weight` tie-breaker |
| Traceability | Aggregate shift metrics | Full hop distance, unfreeze round, conflict cause, & per-op explanations |
