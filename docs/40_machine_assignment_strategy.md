# 40 — Machine Assignment Strategy

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 7 — Basic Flexible Job Shop Scheduling Engine  
> **Document Purpose:** Document how [`machine_selector.py`](../src/scheduling/machine_selector.py) assigns a selected ready operation to a compatible machine.

---

## 1. Step-by-Step Assignment Procedure

Given a ready operation `op` with `op_ready_time = max(order.release_time, max(pred.end_time))`:
1. Retrieve all compatible machines (`CAN_RUN_ON` edges) from the Manufacturing Genome.
2. For each compatible machine `m`:
   - Query `ProcessingTimeEstimator.estimate(op, m)` for estimated duration $d_m$.
   - Read current `machine_available_time[m]` (the finish time of the last operation on `m`, initially `0.0`).
   - Compute earliest feasible start: $s_m = \max(\text{op\_ready\_time},\; \text{machine\_available\_time}[m])$.
   - Compute completion time: $e_m = s_m + d_m$.
3. Select the winning machine according to the configured strategy, assign the operation, and update `machine_available_time[m] = e_m`.

---

## 2. Configurable Strategies

| Strategy Key | Selection Sort Key | Intuition |
|---|---|---|
| **`earliest_completion_time`** *(Default)* | `(end_time, start_time, -compatibility_score, machine_id)` | Picks the compatible machine that **finishes the operation soonest** (balances speed, wait time, and suitability). |
| **`earliest_available_machine`** | `(machine_free_time, end_time, -compatibility_score, machine_id)` | Picks whichever compatible machine becomes **free soonest**, regardless of speed differences. |
