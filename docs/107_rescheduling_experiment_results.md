# 107 — Phase 14 Rescheduling Experiment Results

## 1. Experiment Suite Overview
Evaluated **8 core scenarios** (`RESCH01`–`RESCH08`) covering machine breakdowns, maintenance, late downtime, processing delays, all three interruption policies (`PREEMPTIVE_RESUME`, `NON_PREEMPTIVE`, `RESTART`), seeded random disruptions on both Phase 11 GA (`SCH_GA_S42`, Makespan `406.63 min`) and Phase 12 NSGA-II (`NSGA2_v1_S404_PF01`), plus **10 additional multi-seed consistency trials** (`seed = 11, 22, 33, 44, 55` on `RESCH01` & `RESCH06`).

- **Feasibility**: `100%` (`full_feasible = True`, `selective_feasible = True` across all `8` scenarios and all `10` multi-seed trials).
- **Mean Makespan (min)**: No-Rescheduling = `449.95`, Full = `444.37`, Selective = `444.69`.
- **Mean Tardiness**: `0.0 min` across all recovered schedules (`0` tardy orders).
- **Mean Changed Operations**: Full = `15.25`, Selective = `14.75` (`2.92%` average reduction; up to `9.1%` in `RESCH08`).
- **Mean Stability Index**: Full = `0.39`, Selective = `0.41`.
- **Mean Runtime Speedup (Full / Selective)**: `1.16x` (up to `1.31x` in `RESCH04`).

## 2. Pairwise Results Table (`artifacts/rescheduling/phase14/phase14_summary.json`)

| Experiment | Policy | No-Resched Mk | Full Mk | Sel Mk | Full Chg | Sel Chg | Full Reassign | Sel Reassign | Frozen Retained | Expanded Unfrozen | Speedup |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `RESCH01_M01_BREAKDOWN_PREEMPT` | `PREEMPTIVE_RESUME` | 451.63 | 449.13 | 451.63 | 14 | 13 | 2 | 1 | 3 | 7 | 0.97x |
| `RESCH02_M01_BREAKDOWN_NONPREEMPT` | `NON_PREEMPTIVE` | 451.63 | 437.32 | 437.32 | 12 | 12 | 1 | 1 | 3 | 7 | 1.30x |
| `RESCH03_M01_BREAKDOWN_RESTART` | `RESTART` | 456.63 | 449.13 | 456.63 | 14 | 13 | 2 | 1 | 3 | 7 | 0.86x |
| `RESCH04_M04_DOWNTIME_LATE` | `PREEMPTIVE_RESUME` | 454.48 | 454.48 | 454.48 | 5 | 5 | 0 | 0 | 3 | 3 | 1.31x |
| `RESCH05_MAINT_AND_DELAY` | `PREEMPTIVE_RESUME` | 425.04 | 425.04 | 425.04 | 18 | 18 | 0 | 0 | 6 | 14 | 1.24x |
| `RESCH06_RANDOM_S42_GA` | `PREEMPTIVE_RESUME` | 437.40 | 439.70 | 430.98 | 23 | 23 | 2 | 1 | 0 | 15 | 1.10x |
| `RESCH07_RANDOM_S101_NSGA2` | `PREEMPTIVE_RESUME` | 454.02 | 453.06 | 454.02 | 14 | 14 | 3 | 1 | 7 | 12 | 1.26x |
| `RESCH08_HEAVY_EARLY_CASCADE` | `PREEMPTIVE_RESUME` | 468.76 | 447.11 | 447.39 | 22 | 20 | 3 | 1 | 3 | 13 | 1.25x |

## 3. Multi-Seed Statistical Consistency
- Across seeds `{11, 22, 33, 44, 55}` on `RESCH01`, Selective consistently kept `changed_ops = 13` vs Full's `14` (`stability = 0.48` vs `0.44`, `reassignments = 1` vs `1..3`) with deterministic Makespan `451.63` vs Full's `449.13`.
- Across seeds `{11, 22, 33, 44, 55}` on `RESCH06` (rolling 3-breakdown cascade), Selective outperformed Full Makespan on **every seed** (`429.54–431.27 min` vs Full's `439.70–447.24 min`, a `-8.43` to `-17.70 min` advantage) while using fewer machine reassignments (`1..2` vs `3`).
