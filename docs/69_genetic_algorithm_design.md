# Phase 11 — Genetic Algorithm Scheduling Design

## 1. Purpose in AMG-DM

Phase 7 established constructive dispatching heuristics (`FCFS`, `SPT`, `EDD`, `PRIORITY`) for AMG-DM's Flexible Job Shop Scheduling Problem (FJSP). Dispatch rules make purely local step-by-step decisions, often leaving machine idle gaps or assigning overloaded bottlenecks.

Phase 11 introduces a **single-objective Genetic Algorithm (GA)** under `src/optimization/` to search combinations of **operation sequences** and **compatible machine assignments**, minimizing schedule **Makespan** while strictly satisfying every precedence, compatibility, release-time, and non-overlap constraint.

---

## 2. Evolutionary Optimization Workflow

Implemented in [ga_engine.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/genetic_algorithm/ga_engine.py):
1. **Context Loading & Duration Precomputation (`load_optimization_context`)**: Loads V1 entities, Manufacturing Genome DAG, and precomputes `(operation_id, machine_id)` processing times via `UnifiedDurationEstimator` (Priority 1: Phase 10 Selected ML model -> Priority 2: Phase 7 historical estimator -> Priority 3: deterministic formula).
2. **Initial Population (`generate_initial_population`)**: Generates `population_size = 50` valid chromosomes combining heuristic seeds (`FCFS`, `SPT`, `EDD`, `PRIORITY`) with randomized valid topological individuals.
3. **Decoding & Independent Fitness Evaluation**: Every chromosome is decoded into a Phase 7 `BuiltSchedule` ([decoding.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/genetic_algorithm/decoding.py)), independently validated with Phase 7's `validate_schedule()`, and scored for Makespan (`fitness.py`).
4. **Elitism (`preserve_elites`)**: Copies the top `elite_count = 2` unique feasible solutions unaltered to the next generation.
5. **Selection, Crossover & Mutation**: Selects parents via 3-way `tournament_selection`, combines parents using Precedence-Preserving Order Crossover (`crossover_chromosomes`, `p = 0.80`), applies `mutate_chromosome` (`p = 0.15`), and repairs constraints (`repair_chromosome`).
6. **Termination & Final Independent Check**: Runs until `max_generations` (100), optional runtime budget, or improvement patience, then re-validates the best overall solution through Phase 7's independent validator.

---

## 3. Package Layout

```text
src/optimization/
├── schedule_evaluator.py         # UnifiedDurationEstimator (ML/Phase7/fallback) & ScheduleEvaluator
├── optimization_metrics.py       # Fair baseline benchmarking & multi-seed GA aggregation
├── optimization_report.py        # CSV exports + SVG Gantt/convergence/comparison plots + CLI
└── genetic_algorithm/
    ├── ga_config.py              # GAConfig dataclass (validated parameters)
    ├── chromosome.py             # ScheduleChromosome & structural validity checks
    ├── encoding.py               # BuiltSchedule <-> Chromosome encoder & topological generator
    ├── repair.py                 # Completeness, compatibility, and topological repair
    ├── decoding.py               # Active gap-aware FJSP decoder reusing BuiltSchedule/ScheduledOperation
    ├── fitness.py                # Feasibility-first Makespan maximization score
    ├── population.py             # Seeded + randomized initial population builder
    ├── selection.py              # Tournament selection
    ├── crossover.py              # POX sequence + uniform machine crossover
    ├── mutation.py               # Sequence swap/insert + compatible machine mutation
    ├── elitism.py                # Top-k deduplicated elite preservation
    ├── termination.py            # Generation/runtime/patience termination checks
    └── ga_engine.py              # Main evolutionary loop & history tracker
```
