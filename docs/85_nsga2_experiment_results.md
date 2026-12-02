# Phase 12 — NSGA-II Experimental Results (`v1`)

## 1. Experiment Configuration

- **Dataset:** Synthetic `v1` (`25` operations, `5` orders, `4` machines, `20` precedence edges)
- **Duration Source:** `ml_selected` (`ml_selected_linear_regression`, Phase 10 selected predictor)
- **Hyperparameters:** `population_size = 50`, `generations = 100`, `crossover_probability = 0.80`, `mutation_probability = 0.15`, `tournament_size = 2`
- **Seeds Executed (`5` independent runs):** `[42, 101, 202, 303, 404]`

---

## 2. Per-Seed Results (`nsga2_experiment_results.csv`)

| Seed | Pareto Size | Min Makespan (min) | Min Tardiness (min) | Min Cost (INR) | Min Energy (kWh) | Norm HV | Spacing | GD | IGD | Feasible Rate | Runtime (s) |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: |
| `42` | 14 | 406.63 | 0.0 | 6385.70 | 98.575 | 0.372367 | 0.007729 | 0.004449 | 0.003425 | 100.0% | 10.7865 |
| `101` | 12 | 406.63 | 0.0 | 6385.70 | 98.575 | 0.372270 | 0.009592 | 0.004715 | 0.005852 | 100.0% | 10.7503 |
| `202` | 15 | 406.63 | 0.0 | 6385.70 | 98.575 | 0.372385 | 0.007549 | 0.004006 | 0.002265 | 100.0% | 9.9500 |
| `303` | 11 | 406.63 | 0.0 | 6385.70 | 98.575 | 0.372379 | 0.012543 | 0.000684 | 0.005396 | 100.0% | 10.8246 |
| **`404`** | **14** | **406.63** | **0.0** | **6385.70** | **98.575** | **0.372488** | **0.009176** | **0.000000** | **0.000000** | **100.0%** | **9.8486** |

- **Mean Normalized Hypervolume:** `0.372378 ± 0.000077` (very tight cross-seed stability)
- **Mean Pareto Front Size:** `13.2` distinct trade-off schedules (`infeasible_candidates_seen = 0` across all runs)
- **Mean Runtime:** `10.432 s` per run

---

## 3. Extracted Pareto Front (`NSGA2_v1_S404`, 14 Non-Dominated Schedules)

| Solution ID | Makespan (min) | Tardiness (min) | Cost (INR) | Energy (kWh) | Utilization (%) | Idle Time (min) | Crowding Dist |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `NSGA2_v1_S404_PF01` | **406.63** | 0.0 | 6485.63 | 100.695 | **58.69** | 671.88 | `inf` |
| `NSGA2_v1_S404_PF02` | 408.07 | 0.0 | 6475.44 | 100.435 | 58.59 | 675.98 | 0.3087 |
| `NSGA2_v1_S404_PF03` | 408.36 | 0.0 | 6472.47 | 100.385 | 58.53 | 677.41 | 0.6213 |
| `NSGA2_v1_S404_PF04` | 416.94 | 0.0 | 6451.43 | 99.963 | 57.33 | 711.68 | 0.6213 |
| `NSGA2_v1_S404_PF05` | 417.23 | 0.0 | 6448.46 | 99.912 | 57.27 | 713.11 | 0.4391 |
| `NSGA2_v1_S404_PF06` | 426.84 | 0.0 | 6438.27 | 99.653 | 56.08 | 749.89 | 0.3660 |
| `NSGA2_v1_S404_PF07` | 430.67 | 0.0 | 6438.19 | 99.685 | 55.52 | 766.22 | 0.2262 |
| `NSGA2_v1_S404_PF08` | 430.96 | 0.0 | 6435.22 | 99.635 | 55.47 | 767.65 | 0.1543 |
| `NSGA2_v1_S404_PF09` | 434.67 | 0.0 | 6433.14 | 99.584 | 55.01 | 782.22 | 0.5088 |
| `NSGA2_v1_S404_PF10` | **435.71** | 0.0 | **6414.26** | **99.180** | 54.92 | 785.59 | 0.6984 |
| `NSGA2_v1_S404_PF11` | 446.17 | 0.0 | 6408.85 | 99.053 | 53.67 | 826.87 | 0.5081 |
| `NSGA2_v1_S404_PF12` | 449.44 | 0.0 | 6401.02 | 98.903 | 53.27 | 840.13 | 0.3184 |
| `NSGA2_v1_S404_PF13` | 453.15 | 0.0 | 6398.94 | 98.852 | 52.85 | 854.70 | 0.5452 |
| `NSGA2_v1_S404_PF14` | 462.75 | 0.0 | **6385.70** | **98.575** | 51.77 | 892.72 | `inf` |

- Notice how `seed=404` hypervolume progressed monotonically from `0.303446` (Gen 1, 5 Front-1 pts) -> `0.357518` (Gen 10, 13 Front-1 pts) -> `0.370898` (Gen 11, Makespan hits `406.63`) -> `0.372488` (converged cleanly from Gen 84–100 with `50/50` population on Front 1).
