# Phase 11 — GA vs Phase 7 Baseline Comparison

## 1. Fair Comparison Protocol

All five approaches (**`FCFS`**, **`SPT`**, **`EDD`**, **`PRIORITY`**, and **Genetic Algorithm**) executed on the **exact same**:
- V1 dataset (`data/processed/v1/`, `5` orders, `25` operations, `4` machines)
- Genome precedence DAG (`20` precedence edges) & machine compatibility map
- Selected Phase 10 ML processing-time estimates (`ml_selected_linear_regression`)
- Phase 7 independent schedule validator (`validate_schedule`) & KPI formulas (`compute_schedule_metrics`)

---

## 2. Observed Benchmark Results (`ga_baseline_comparison.csv`)

| Algorithm | Makespan (min) | Total Tardiness (min) | On-Time Orders | Total Cost (INR) | Total Energy (kWh) | Machine Util (%) | Idle Time (min) | Feasible | Runtime (s) |
| :--- | ---: | ---: | :---: | ---: | ---: | ---: | ---: | :---: | ---: |
| `FCFS` | 484.88 | 0.0 | `5 / 5` | 6674.88 | 103.943 | 49.22 | 984.82 | `True` | 0.002031 |
| `EDD` | 677.59 | 0.0 | `5 / 5` | 6976.18 | 108.671 | 34.76 | 1768.33 | `True` | 0.001822 |
| `PRIORITY` | 695.87 | 155.87 | `4 / 5` | 6976.18 | 108.671 | 33.84 | 1841.45 | `True` | 0.001647 |
| `SPT` | 741.40 | 144.31 | `2 / 5` | 6937.05 | 108.070 | 31.75 | 2023.95 | `True` | 0.001876 |
| **`GA (Best Run, seed=42)`** | **406.63** | **0.0** | **`5 / 5`** | **6643.24** | **103.574** | **58.52** | **674.76** | `True` | 7.1007 |
| **`GA (Mean of 5 Seeds)`** | **410.82** | **0.0** | **`5 / 5`** | **6588.96** | **102.540** | **57.98** | **690.86** | `True` | 6.7413 |

---

## 3. Comparative Findings

1. **Substantial Makespan Reduction**: GA (Best: `406.63 min`, Mean: `410.82 min`) outperforms the strongest baseline **`FCFS` (`484.88 min`) by `78.25 min` (`-16.14%` best, `-15.27%` mean)** and outperforms `EDD`/`PRIORITY`/`SPT` by `40%–45%`.
2. **Higher Machine Utilization & Zero Tardiness**: Average machine utilization climbs from `49.22%` (`FCFS`) to `58.52%` (`GA Best`), eliminating `310.06` minutes of total machine idle time while meeting all `5 / 5` order due times cleanly.
3. **Runtime Trade-Off**: Heuristic rules run in `~2 ms`, whereas 100-generation GA takes `~6.7 s` (`5,000` full schedule decodes + independent validations per run)—fast enough for offline shift scheduling and near-real-time planning, while underscoring why intelligent selective rescheduling matters during sudden shop disruptions (later phases).
