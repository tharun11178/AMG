# 113 — Consolidated Research Experiment Summary (Phases 7–14)

## 1. Compatible Method Comparison (`ml_selected_linear_regression`, V1)
All compared methods below share identical `25`-operation (`O001`–`O005`) FJSP constraints and `ml_selected_linear_regression` duration predictions (`Phase 11 & Phase 12` benchmarks):

| Method | Makespan (min) | Total Tardiness (min) | Cost (INR) | Energy (kWh) | Utilization % | Feasibility |
|---|---:|---:|---:|---:|---:|---|
| `FCFS` | 484.88 | 0.00 | 6674.88 | 103.943 | 49.22 | True |
| `SPT` | 741.40 | 144.31 | 6937.05 | 108.070 | 31.75 | True |
| `EDD` | 677.59 | 0.00 | 6976.18 | 108.671 | 34.76 | True |
| `PRIORITY` | 695.87 | 155.87 | 6976.18 | 108.671 | 33.84 | True |
| `GA (Best, S42)` | 406.63 | 0.00 | 6643.24 | 103.574 | 58.52 | True |
| `GA (Mean 5 Seeds)` | 410.82 | 0.00 | 6588.96 | 102.540 | 57.98 | True |
| `NSGA-II (Min Makespan PF01)` | 406.63 | 0.00 | 6485.63 | 100.695 | 58.69 | True |
| `NSGA-II (Min Cost/Energy PF14)` | 462.75 | 0.00 | 6385.70 | 98.575 | 51.77 | True |

## 2. Rescheduling Recovery Comparison (Phase 14: 8 Scenarios + 10 Multi-Seed Trials)
- **Original Un-Disrupted Baseline (`SCH_GA_S42`)**: Makespan `406.63 min`, `0.0` tardiness.
- **No-Rescheduling Disrupted (Phase 13)**: Mean makespan degraded to `449.95 min` (`up to 468.76 min`).
- **Full Rescheduling Baseline**: `100%` feasible (`8/8`), mean makespan `444.37 min`, mean changed ops `15.25`, total machine switches `13`, mean stability index `0.39`.
- **Graph-Guided Selective Rescheduling**: `100%` feasible (`8/8` + `10/10` multi-seed trials), mean makespan `444.69 min` (beating Full on all 6 seeds in `RESCH06`: `429.54–431.27` vs `439.70–447.24 min`), mean changed ops `14.75`, total machine switches `6` (`53.8%` reduction), mean stability index `0.41`, mean runtime speedup `1.16x`.
