# AMG-DM Phase 11 — Genetic Algorithm Experiment Summary

- **Dataset:** `v1` (`synthetic`, 5 orders, 25 operations, 4 machines)
- **Processing-Time Source:** `ml_selected` (`ml_selected_linear_regression`)
- **Parameters:** `population_size=50`, `generations=100`, `crossover_prob=0.8`, `mutation_prob=0.15`, `elite_count=2`, `tournament_size=3`
- **Seeds Executed (5 runs):** `[42, 101, 202, 303, 404]`
- **GA Makespan Distribution:** Best = **406.63 min** (seed=42), Mean = **410.82 min**, Worst = **426.13 min**, Std = **8.5823 min**
- **Feasibility Rate:** 100.0%

## Baseline vs GA Comparison Table

| Algorithm | Makespan (min) | Total Tardiness (min) | Total Cost (INR) | Total Energy (kWh) | Utilization (%) | Feasible |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: |
| `FCFS` | 484.88 | 0.0 | 6674.88 | 103.943 | 49.22 | True |
| `SPT` | 741.4 | 144.31 | 6937.05 | 108.07 | 31.75 | True |
| `EDD` | 677.59 | 0.0 | 6976.18 | 108.671 | 34.76 | True |
| `PRIORITY` | 695.87 | 155.87 | 6976.18 | 108.671 | 33.84 | True |
| `GA (Best Run)` | 406.63 | 0.0 | 6643.24 | 103.574 | 58.52 | True |
| `GA (Mean of 5 Seeds)` | 410.82 | 0.0 | 6588.96 | 102.54 | 57.98 | True |
