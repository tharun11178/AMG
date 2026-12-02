# 105 — Constraint Verification and Schedule Validation Rules

Every candidate and final schedule produced by both Full and Selective reschedulers is validated independently via `validate_rescheduled_solution` in `src/rescheduling/schedule_repair.py`:

1. **Phase 7 Schedule Feasibility (`validate_schedule`)**:
   - Completeness: all `25` factory operations present with no duplicates.
   - Time validity: finite timestamps, `end_time >= start_time`.
   - Order release times: `start_time >= order.release_time`.
   - Machine compatibility: assigned `machine_id` exists in Genome `REL_CAN_RUN_ON` set.
   - Precedence edges: every `(pred, succ)` satisfies `succ.start_time >= pred.end_time - eps`.
   - Machine capacity: zero overlapping `[start_time, end_time]` intervals on any machine.
2. **Disruption Outage Avoidance**: No scheduled post-`t_resched` or non-protected interval overlaps any `[event_start_time, recovery_time]` window.
3. **Rescheduling Causal Time Bound**: Movable repaired operations cannot be back-dated prior to `rescheduling_time`.
4. **Immutable History Preservation**: All `COMPLETED` and `IN_PROGRESS_UNAFFECTED` operations keep exact original `machine_id`, `start_time`, and effective `end_time`.
5. **Selective Frozen Lock Enforcement**: Within selective optimization, every retained `FROZEN` operation must retain exact baseline `(machine_id, start_time, end_time)`.
