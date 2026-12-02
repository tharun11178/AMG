# AMG-DM Phase 14 — Graph-Guided Selective Rescheduling Report

## Aggregate Experimental Findings
- Scenarios evaluated: **8** (+ **10** multi-seed consistency trials)
- Feasibility: Full = `True`, Selective = `True`
- Mean Makespan (min): No-Resched = `449.95`, Full = `444.37`, Selective = `444.69`
- Mean Changed Operations: Full = `15.25`, Selective = `14.75` (**2.92% reduction**)
- Mean Stability Index: Full = `0.39`, Selective = `0.41`
- Mean Runtime Speedup (Full / Selective): **1.16x**

## Pairwise Scenario Results

| Experiment | No-Resched Mk | Full Mk | Sel Mk | Full Changed | Sel Changed | Chg Red% | Full Stab | Sel Stab | Frozen | Expanded | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RESCH01_M01_BREAKDOWN_PREEMPT | 451.63 | 449.13 | 451.63 | 14 | 13 | 7.1% | 0.440 | 0.480 | 3 | 7 | 0.97x |
| RESCH02_M01_BREAKDOWN_NONPREEMPT | 451.63 | 437.32 | 437.32 | 12 | 12 | 0.0% | 0.520 | 0.520 | 3 | 7 | 1.30x |
| RESCH03_M01_BREAKDOWN_RESTART | 456.63 | 449.13 | 456.63 | 14 | 13 | 7.1% | 0.440 | 0.480 | 3 | 7 | 0.86x |
| RESCH04_M04_DOWNTIME_LATE | 454.48 | 454.48 | 454.48 | 5 | 5 | 0.0% | 0.800 | 0.800 | 3 | 3 | 1.31x |
| RESCH05_MAINT_AND_DELAY | 425.04 | 425.04 | 425.04 | 18 | 18 | 0.0% | 0.280 | 0.280 | 6 | 14 | 1.24x |
| RESCH06_RANDOM_S42_GA | 437.40 | 439.70 | 430.98 | 23 | 23 | 0.0% | 0.080 | 0.080 | 0 | 15 | 1.10x |
| RESCH07_RANDOM_S101_NSGA2 | 454.02 | 453.06 | 454.02 | 14 | 14 | 0.0% | 0.440 | 0.440 | 7 | 12 | 1.26x |
| RESCH08_HEAVY_EARLY_CASCADE | 468.76 | 447.11 | 447.39 | 22 | 20 | 9.1% | 0.120 | 0.200 | 3 | 13 | 1.25x |
