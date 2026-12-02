# Phase 13 Normal vs Disrupted Impact Report

| Experiment ID | Policy | Orig MS | Disr MS | MS +Δ | Disr Tard | Direct Ops | Indirect Ops | Delayed Orders | Downtime+Maint | Recovery | Cost +Δ (INR) | Energy +Δ (kWh) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `EXP01_BREAKDOWN_PREEMPTIVE` | `PREEMPTIVE_RESUME` | 406.63 | 451.63 | +45.0 | 0.0 | 1 | 12 | 4 | 38.25 | 6.75 | +0.0 | +0.0 |
| `EXP02_BREAKDOWN_NON_PREEMPTIVE` | `NON_PREEMPTIVE` | 406.63 | 451.63 | +45.0 | 0.0 | 1 | 11 | 4 | 38.25 | 6.75 | +0.0 | +0.0 |
| `EXP03_BREAKDOWN_RESTART` | `RESTART` | 406.63 | 456.63 | +50.0 | 0.0 | 1 | 12 | 4 | 38.25 | 6.75 | +41.67 | +0.6666 |
| `EXP04_MAINT_AND_DELAY` | `PREEMPTIVE_RESUME` | 406.63 | 425.04 | +18.41 | 0.0 | 3 | 15 | 5 | 34.0 | 6.0 | +165.0 | +2.5666 |
| `EXP05_SYNTHETIC_RANDOM_S42_GA` | `PREEMPTIVE_RESUME` | 406.63 | 437.4 | +30.77 | 0.0 | 4 | 19 | 5 | 98.37 | 17.3595 | +0.0 | +0.0 |
| `EXP06_SYNTHETIC_RANDOM_S101_NSGA2` | `PREEMPTIVE_RESUME` | 406.63 | 454.02 | +47.39 | 0.0 | 3 | 11 | 4 | 99.02 | 17.475 | +0.0 | +0.0 |
