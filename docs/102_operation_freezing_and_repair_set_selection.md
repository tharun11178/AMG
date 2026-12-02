# 102 — Operation Freezing and Repair Set Selection

## 1. Five-State Classification at `t_resched`
Every scheduled operation is partitioned cleanly by `affected_operation_selector.py`:
1. **`COMPLETED`**: `effective_end <= t_resched`. Strictly immutable history.
2. **`IN_PROGRESS_UNAFFECTED`**: Started strictly before `t_resched`, unaffected (or protected under `NON_PREEMPTIVE`), finishes mid-cut on its current machine without machine teleportation.
3. **`INTERRUPTED_ACTIVE`**: Started before `t_resched` and directly interrupted under `PREEMPTIVE_RESUME` (elapsed work retained if staying on the same machine; full ML duration required if reassigned) or `RESTART` (progress lost, full duration required).
4. **`AFFECTED_UNFINISHED`**: Unstarted at `t_resched` and marked by Genome impact or same-machine queue propagation. Placed in initial repair set.
5. **`UNAFFECTED_UNFINISHED`**: Unstarted at `t_resched` and outside Genome/machine impact. Provisionally **frozen** at its planned `(machine_id, start_time, end_time)`.

## 2. Controlled Conflict-Driven Scope Expansion (`repair_set_builder.py`)
Freezing cannot be blind if downstream timing tightens:
- In each round (`1 .. max_scope_expansion_rounds`), `build_selective_repair_set` probes compact placement of the current `repair_set` against `immutable_ops` and active machine outages (without frozen barriers).
- Any provisionally `FROZEN` operation is unfrozen ONLY if one of three hard conflicts holds:
  1. **Precedence Conflict**: A repaired predecessor completes after `frozen.start_time`.
  2. **Outage Overlap**: The frozen interval intersects an active machine outage.
  3. **Resource Contention Collision**: A repaired operation's earliest compact slot intersects the frozen operation's `[start, end]` on the same machine.
- Unfreezing a conflicting operation triggers `REL_NEXT_OPERATION` downstream propagation within `frozen_ops` and logs an `UnfreezeRecord` (`expansion_round`, `unfreeze_reason`, `conflicting_with`).
