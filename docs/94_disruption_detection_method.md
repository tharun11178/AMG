# Phase 13 — Disruption Detection & Impact Attribution Method

## 1. Real-Time Event Detection Lifecycle (`disruption_detector.py`)

`DisruptionDetector` tracks every scheduled disruption through three explicit lifecycle states:
- `SCHEDULED` -> `ACTIVE` (`register_event_detected`) -> `RECOVERED` (`register_event_recovered`, recording exact recovery timestamp).

---

## 2. Direct vs. Indirect Attribution Rules (`affected_operation_tracker.py`)

Phase 13 never marks unrelated factory operations as affected. Each operation $i$ compares baseline normal execution (`actual_start`, `actual_completion`) against disrupted execution:

1. **`UNAFFECTED`:**
   - Start and completion times match baseline within tolerance ($\le 10^{-3}$ min), and operation experienced zero preemption or processing delay.
2. **`DIRECTLY_AFFECTED`:**
   - Operation actively running on a machine when a breakdown/downtime/maintenance interrupted it (`MACHINE_BREAKDOWN_INTERRUPTED`, etc.), **OR**
   - Operation blocked on a directly disrupted machine during its outage window (`MACHINE_OFFLINE` / `MACHINE_MAINTENANCE` / `MACHINE_RECOVERING`), **OR**
   - Operation explicitly hit by a `PROCESSING_DELAY` event (`PROCESSING_TIME_DELAY`).
3. **`INDIRECTLY_AFFECTED`:**
   - Operation delayed purely through cascading factory dependencies without being directly blocked by an outage itself:
     - `PREDECESSOR_DELAY (<pred_ids>)`: predecessor operation in the Genome DAG finished late.
     - `DOWNSTREAM_MACHINE_QUEUE (<machine_id>)`: earlier delayed operations occupied its assigned machine cleanly past its baseline start time.
