# 103 — Compatibility-Aware Machine Reassignment Logic

## 1. Beyond Machine-ID Ordering
Machine IDs (`M01`–`M04`) never drive fallback selection by alphabetical order. Instead, `machine_reassignment.py` queries Phase 6 `REL_CAN_RUN_ON` candidate machines paired with `UnifiedDurationEstimator` (`ml_selected`).

## 2. Candidate Evaluation Criteria
For each compatible machine `m_id` of an operation in the repair set:
1. **Busy Interval Construction (`build_busy_intervals`)**: Merges fixed operations (`immutable` + currently `frozen` + previously scheduled repair operations) with all disruption outage windows `[event_start_time, recovery_time]` on `m_id`.
2. **Preemption & Reassignment Duration Semantics**:
   - Same machine under `PREEMPTIVE_RESUME`: remaining work = `max(0, planned_duration - elapsed_work) + extra_delay`.
   - Switched alternate machine: full ML processing time on the new machine + `extra_delay` (reflecting re-fixturing and different machine speed/compatibility).
3. **Earliest Gap-Filling Insertion (`find_earliest_slot`)**: Finds the earliest interval `>= max(t_resched, order_release, max_predecessor_end)` that avoids overlapping busy slots or outages.
4. **Deterministic Ranking**: Ranks candidates by `(feasible_end, processing_time, -compatibility_score, stay_on_original_tiebreak, machine_id)` and records explicit `reassignment_reason`.
