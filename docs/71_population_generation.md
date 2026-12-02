# Phase 11 — Initial Population Generation

## 1. Strategy (`population.py`)

A purely random initial population wastes early generations rediscovering reasonable schedules, whereas an all-heuristic population collapses into zero diversity. Therefore, `generate_initial_population()` builds `population_size` (default `50`) distinct, constraint-valid chromosomes using a **hybrid strategy**:

1. **Heuristic-Seeded Chromosomes (up to 4 individuals when `seed_with_baselines=True`)**:
   - Executes Phase 7's deterministic dispatching heuristics (**`FCFS`, `SPT`, `EDD`, `PRIORITY`**) on the exact same precomputed duration estimator.
   - Encodes each resulting `BuiltSchedule` into a `ScheduleChromosome` via `encode_schedule_to_chromosome()` and passes it through `repair_chromosome()`.
   - Ensures Generation 1 immediately matches or beats the strongest Phase 7 baseline (`FCFS` = `484.88 min` under `ml_selected`).
2. **Randomized Topological Chromosomes (remaining `46` individuals)**:
   - Uses `generate_random_topological_sequence()` (Kahn's topological sort breaking ties uniformly via seeded `rng.choice(ready)`) so every random sequence already satisfies 100% of predecessor edges before any repair is needed.
   - Uses `generate_random_machine_assignment()` to uniformly sample one compatible machine per operation from Genome compatibility sets.

---

## 2. Population Diversity Verification

Across V1 experiments (`population_size = 50`, `seed = 42`), Generation 1 starts with **`50 / 50` unique canonical chromosome signatures** spanning makespans from **`484.88 min`** (best) up to **`716.52 min`** (worst) with population average **`572.42 min`**, providing rich genetic material for selection and crossover.
