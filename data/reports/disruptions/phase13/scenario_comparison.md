# Phase 13 Interruption Policy & Scenario Comparison

Compares `PREEMPTIVE_RESUME`, `NON_PREEMPTIVE`, and `RESTART` under identical `M01` breakdown at `t=125.0` min (`45.0` min outage), plus mixed maintenance/delay and multi-disruption random runs.

| Experiment ID | Makespan Δ | Tardiness Δ | Total Affected Ops | Newly Tardy Orders | Cost Δ (INR) | Energy Δ (kWh) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `EXP01_BREAKDOWN_PREEMPTIVE` | +45.0 (11.07%) | +0.0 | 13/25 | 0 | +0.0 | +0.0 |
| `EXP02_BREAKDOWN_NON_PREEMPTIVE` | +45.0 (11.07%) | +0.0 | 12/25 | 0 | +0.0 | +0.0 |
| `EXP03_BREAKDOWN_RESTART` | +50.0 (12.3%) | +0.0 | 13/25 | 0 | +41.67 | +0.6666 |
| `EXP04_MAINT_AND_DELAY` | +18.41 (4.53%) | +0.0 | 18/25 | 0 | +165.0 | +2.5666 |
| `EXP05_SYNTHETIC_RANDOM_S42_GA` | +30.77 (7.57%) | +0.0 | 23/25 | 0 | +0.0 | +0.0 |
| `EXP06_SYNTHETIC_RANDOM_S101_NSGA2` | +47.39 (11.65%) | +0.0 | 14/25 | 0 | +0.0 | +0.0 |
