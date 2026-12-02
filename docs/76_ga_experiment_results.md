# Phase 11 — Genetic Algorithm Multi-Seed Experiment Results (`v1`)

## 1. Experimental Setup

- **Dataset:** Synthetic `v1` (`5` orders, `25` operations, `4` machines, `20` precedence edges, `14` flexible multi-machine operations + `11` single-machine operations).
- **Duration Source:** `ml_selected` (`ml_selected_linear_regression` from Phase 10, `ml_selected_available = True`).
- **Configuration:** `population_size = 50`, `generations = 100`, `crossover_probability = 0.80`, `mutation_probability = 0.15`, `elite_count = 2`, `tournament_size = 3`.
- **Independent Seeds Tested (5 Runs):** `[42, 101, 202, 303, 404]`.

---

## 2. Per-Seed Results (`ga_experiment_results.csv`)

| Seed | Makespan (min) | Total Tardiness (min) | On-Time Orders | Total Cost (INR) | Total Energy (kWh) | Utilization (%) | Idle Time (min) | Feasible | Runtime (s) | Repair Events |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`42`** | **406.63** | 0.0 | `5 / 5` | 6643.24 | 103.574 | 58.52 | 674.76 | `True` | 7.1007 | 572 |
| `101` | 408.07 | 0.0 | `5 / 5` | 6565.25 | 102.019 | 58.30 | 680.69 | `True` | 6.5121 | 541 |
| **`202`** | **406.63** | 0.0 | `5 / 5` | **6533.93** | **101.591** | **58.82** | **669.80** | `True` | 6.5118 | 566 |
| **`303`** | **406.63** | 0.0 | `5 / 5` | 6567.98 | 102.101 | 58.46 | 675.73 | `True` | 6.6808 | 560 |
| `404` | 426.13 | 0.0 | `5 / 5` | 6634.40 | 103.415 | 55.80 | 753.32 | `True` | 6.9009 | 580 |

---

## 3. Aggregate Statistics & Convergence (`seed=42`)

- **Best Makespan:** **`406.63 min`** (achieved independently by 3 of 5 seeds: `42`, `202`, `303`)
- **Average Makespan:** **`410.82 min`**
- **Worst Makespan:** **`426.13 min`** (`seed = 404`)
- **Standard Deviation:** **`8.5823 min`**
- **Average Runtime per Run:** **`6.7413 s`**
- **Feasibility Rate:** **`100.0% (5 / 5 runs)`**, `0` constraint errors across all runs via Phase 7 independent validator.
- **Convergence Trajectory (`seed=42`):** Starts at Gen 1 with Best = `484.88 min` (Population Avg = `572.42 min`, `50/50` unique), drops rapidly at Gen 2 (`436.26 min`, `-48.62`), Gen 7 (`427.30 min`), Gen 9 (`424.18 min`), Gen 13 (`408.36 min`), and reaches **`406.63 min`** at **Gen 27**, remaining stable through Gen 100 while maintaining `40–50` unique chromosomes per generation.
- **Insight for Phase 12:** Notice that `seed=42`, `seed=202`, and `seed=303` all reach identical Makespan (`406.63 min`) yet yield meaningfully different Total Cost (`6643.24` vs `6533.93` INR) and Energy (`103.574` vs `101.591` kWh)—demonstrating multiple alternate schedules along a Pareto frontier for Phase 12 NSGA-II.
