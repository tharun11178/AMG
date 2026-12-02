# Phase 13 — Machine Failure Simulation & Interruption Policies

## 1. Event Queue Integration & Same-Timestamp Ordering

`DisruptionEventQueue` extends Phase 8's priority heap with cancellation (`cancelled_event_ids`) and strict deterministic same-timestamp priorities (`EXTENDED_EVENT_PRIORITY`):
1. `ORDER_RELEASE` (`1`)
2. `OPERATION_COMPLETE` (`2`) — completions at exact boundary `t` finish cleanly before simultaneous outages.
3. `MACHINE_RECOVERY_COMPLETE` / `MACHINE_DOWNTIME_END` / `MAINTENANCE_END` (`3`) — machine recovers before queued starts at `t`.
4. `MACHINE_IDLE` (`4`), `ORDER_COMPLETE` (`5`)
5. Outage starts & delays (`6`: `MACHINE_BREAKDOWN`, `MACHINE_DOWNTIME_START`, `MAINTENANCE_START`, `PROCESSING_DELAY`) — take machine `OFFLINE` BEFORE simultaneous `OPERATION_START`!
6. `MACHINE_RECOVERY_START` (`7`), `OPERATION_START` (`8`)

Overlapping outages on an already-down machine queue cleanly in `machine.deferred_disruptions` without losing events or causing state conflicts.

---

## 2. Running Operation Interruption Policies (`DisruptionConfig.interruption_policy`)

| Policy | Behavior During Active Running Operation | Engineering Trade-Off |
| :--- | :--- | :--- |
| **`PREEMPTIVE_RESUME`** | Stops active op immediately (`BUSY -> OFFLINE`), preserves partial progress (`worked`), resumes remaining work (`remaining`) upon recovery. | Accurate when parts/tools can pause safely mid-cycle without scrapping work; no extra busy cost/energy waste. |
| **`NON_PREEMPTIVE`** | Active operation finishes uninterrupted; machine outage takes effect immediately at its completion time (`effective_start = op_end`). | Models non-interruptible thermal/curing/precision cuts; shields current op while delaying downstream queue. |
| **`RESTART`** | Stops active op, discards all partial progress (`wasted_rework_time += worked`), restarts from full duration after recovery. | Models brittle processes where interruption ruins surface/tolerance; increases both Makespan AND machine cost/energy. |
