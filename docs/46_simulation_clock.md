# 46 — Event-Driven Simulation Clock

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 8 — Factory Simulation & Execution Environment  
> **Document Purpose:** Document how [`simulation_clock.py`](../src/simulation/simulation_clock.py) advances simulated time efficiently and safely.

---

## 1. Event-Driven Advancement vs. Fixed Time-Stepping

Instead of looping minute by minute (`t = 0, 1, 2, ..., 471`), `SimulationClock` advances **directly to the timestamp of the next chronological event** in the `EventQueue`:
- At `t = 0.0`, `O004-01` starts on `M02` with completion at `t = 22.7`.
- Rather than spinning through 22 empty ticks, `clock.advance_to(22.7)` jumps straight to `22.7`.
- Time unit is standardized to **minutes** (Phase 1 convention).

## 2. Safety & Consistency Rules

- `start_time` must be `>= 0.0`.
- `advance_to(target_time)` raises `ValueError` if `target_time < current_time - 1e-9`, guaranteeing monotonic non-decreasing simulation time.
- Equal timestamps (`target_time == current_time`) are permitted so simultaneous events execute cleanly in priority order.
