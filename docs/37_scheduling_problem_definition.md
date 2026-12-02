# 37 — Scheduling Problem Definition & Core Concepts

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 7 — Basic Flexible Job Shop Scheduling Engine  
> **Document Purpose:** Define the Flexible Job Shop Scheduling Problem (FJSP) in beginner-friendly terms and distinguish scheduling, machine assignment, dispatching rules, optimization, and feasibility.

---

## 1. What Is Flexible Job Shop Scheduling (FJSP)?

In our simulated factory (`4` machines `M01`–`M04`, `5` orders `O001`–`O005`, `25` operations), each order must pass through a sequence of manufacturing steps. Unlike a rigid Job Shop where every step is locked to a single machine, an **FJSP** gives flexible operations (like **Drilling**, **Cutting**, and **Inspection**) multiple compatible machines.

To build a schedule, `src/scheduling/` must answer four questions for every operation:
1. **Which operation should be scheduled next?**
2. **Which compatible machine should execute it?**
3. **At what `start_time` (in minutes) can it begin?**
4. **At what `end_time` will it finish?**

---

## 2. Five Key Concepts (Beginner-Friendly Distinction)

| Concept | Plain-English Definition | Role in AMG-DM Phase 7 |
|---|---|---|
| **1. Scheduling** | Deciding the exact sequence and `[start_time, end_time]` timeline of all operations across all machines. | Handled end-to-end by `schedule_builder.py` and `scheduling_engine.py`. |
| **2. Machine Assignment** | Choosing **which** compatible machine will execute a given operation (e.g., `M03` vs. `M01` for Drilling). | Handled by `machine_selector.py` (`earliest_completion_time` or `earliest_available_machine`). |
| **3. Dispatching Rules** | Fast, greedy priority rules (`FCFS`, `SPT`, `EDD`, `PRIORITY`) that pick **which** ready operation goes next without global search. | Handled by `operation_selector.py`. |
| **4. Feasibility** | Whether a schedule obeys **every** hard constraint (precedence, capacity, compatibility, release times, positive durations). | Verified independently by `schedule_validator.py`. |
| **5. Optimization** | Searching across many candidate schedules (via GA or NSGA-II) to improve makespan, tardiness, cost, or energy beyond greedy baselines. | Intentionally **deferred** to Phases 11–12. Phase 7 builds feasible baselines first. |
