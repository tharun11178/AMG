# AMG-DM Phase 12 — NSGA-II Experiment & Pareto Summary

- **Dataset:** `v1` (`synthetic`, [42, 101, 202, 303, 404])
- **Processing-Time Source:** `ml_selected` (`ml_selected_linear_regression`)
- **Hypervolume Reference (Ideal / Nadir):** `[339.42, 0.0, 5673.65, 88.352]` / `[852.61, 200.0, 7673.8, 119.538]`
- **Mean Normalized 4D Hypervolume:** `0.372378 (+/- 7.7e-05)`
- **Mean Pareto Front Size:** `13.2` | **Feasibility Rate:** `100.0%`

## Per-Seed NSGA-II Experiments

| Seed | Pareto Size | Min Makespan | Min Tardiness | Min Cost (INR) | Min Energy (kWh) | Norm HV | Spacing | GD | IGD | Runtime (s) |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | 14 | 406.63 | 0.0 | 6385.7 | 98.575 | 0.372367 | 0.007729 | 0.004449 | 0.003425 | 10.7865 |
| 101 | 12 | 406.63 | 0.0 | 6385.7 | 98.575 | 0.37227 | 0.009592 | 0.004715 | 0.005852 | 10.7503 |
| 202 | 15 | 406.63 | 0.0 | 6385.7 | 98.575 | 0.372385 | 0.007549 | 0.004006 | 0.002265 | 9.95 |
| 303 | 11 | 406.63 | 0.0 | 6385.7 | 98.575 | 0.372379 | 0.012543 | 0.000684 | 0.005396 | 10.8246 |
| 404 | 14 | 406.63 | 0.0 | 6385.7 | 98.575 | 0.372488 | 0.009176 | 0.0 | 0.0 | 9.8486 |

## Phase 11 GA vs Phase 12 NSGA-II Trade-off Comparison

| Algorithm / Pick | Makespan (min) | Tardiness (min) | Cost (INR) | Energy (kWh) | Feasible |
| :--- | ---: | ---: | ---: | ---: | :---: |
| `Phase 11 GA (Makespan-Only)` | 406.63 | 0.0 | 6643.24 | 103.574 | True |
| `NSGA-II (Fastest Pareto Pick)` | 406.63 | 0.0 | 6485.63 | 100.695 | True |
| `NSGA-II (Balanced Utopia Pick)` | 435.71 | 0.0 | 6414.26 | 99.18 | True |
| `NSGA-II (Lowest Cost Pick)` | 462.75 | 0.0 | 6385.7 | 98.575 | True |
| `NSGA-II (Lowest Energy Pick)` | 462.75 | 0.0 | 6385.7 | 98.575 | True |
