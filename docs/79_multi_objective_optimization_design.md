# Phase 12 — Multi-Objective Optimization Design

## 1. Why Single-Objective Makespan GA Is Insufficient

Phase 11 demonstrated that single-objective GA reduces V1 Makespan (`484.88 min` FCFS -> `406.63 min`). However, Phase 11 experiments also revealed a critical limitation: independent GA runs reaching the exact same Makespan (`406.63 min`) differed by over `109 INR` in cost (`6643.24` vs `6533.93 INR`) and nearly `2 kWh` in energy (`103.574` vs `101.591 kWh`).

In real Flexible Job Shops, objectives inherently conflict:
- Assigning an operation to a high-speed CNC lowers Makespan and reduces tardiness risk, yet often increases hourly operating cost and rated kW energy draw.
- Assigning slower, cheaper machines lowers cost and energy while extending completion times.

Rather than collapsing four disparate physical units (**minutes**, **INR**, **kWh**) into arbitrary subjective weights before optimization, **Phase 12** optimizes all four objectives simultaneously via **NSGA-II (Non-dominated Sorting Genetic Algorithm II)** to return a **Pareto front** of feasible trade-off schedules.

---

## 2. Reused & Extended Architecture (`src/optimization/`)

Phase 12 extends Phase 11 without creating a disconnected scheduling engine:
- **Reused Phase 6 / 7 / 10 / 11 components:** `ScheduleChromosome`, `decode_chromosome()`, `repair_chromosome()`, `crossover_chromosomes()`, `mutate_chromosome()`, `TerminationChecker`, `load_optimization_context()` (`UnifiedDurationEstimator` using Phase 10's `ml_selected` model), and Phase 7's independent `validate_schedule()`.
- **Added NSGA-II Modules (`src/optimization/nsga2/`):**
  - `nsga2_config.py`, `objective_evaluator.py`, `non_dominated_sorting.py`, `crowding_distance.py`, `selection.py`, `population.py`, `pareto_extractor.py`, `decision_support.py`, `nsga2_engine.py`
- **Metrics, Plots & Benchmarks:**
  - `multi_objective_metrics.py`, `multi_objective_visualization.py`, `nsga2_report.py`
