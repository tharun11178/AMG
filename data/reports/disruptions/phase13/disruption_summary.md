# Phase 13 Disruption Experiment Summary

All experiments run over **synthetic V1 factory data** reusing Phase 8 discrete-event execution semantics without repairing the baseline schedule (rescheduling is reserved for Phase 14).

## Generated Disruption Scenarios

| Experiment ID | Schedule | Source | Policy | Events | Seed | Types |
| :--- | :--- | :--- | :--- | ---: | ---: | :--- |
| `EXP01_BREAKDOWN_PREEMPTIVE` | `SCH_GA_S42` | `phase11_ga` | `PREEMPTIVE_RESUME` | 1 | 42 | `MACHINE_BREAKDOWN` |
| `EXP02_BREAKDOWN_NON_PREEMPTIVE` | `SCH_GA_S42` | `phase11_ga` | `NON_PREEMPTIVE` | 1 | 42 | `MACHINE_BREAKDOWN` |
| `EXP03_BREAKDOWN_RESTART` | `SCH_GA_S42` | `phase11_ga` | `RESTART` | 1 | 42 | `MACHINE_BREAKDOWN` |
| `EXP04_MAINT_AND_DELAY` | `SCH_GA_S42` | `phase11_ga` | `PREEMPTIVE_RESUME` | 2 | 42 | `PROCESSING_DELAY,MAINTENANCE` |
| `EXP05_SYNTHETIC_RANDOM_S42_GA` | `SCH_GA_S42` | `phase11_ga` | `PREEMPTIVE_RESUME` | 3 | 42 | `MACHINE_BREAKDOWN,MACHINE_BREAKDOWN,MACHINE_BREAKDOWN` |
| `EXP06_SYNTHETIC_RANDOM_S101_NSGA2` | `NSGA2_v1_S404_PF01` | `phase12_pareto` | `PREEMPTIVE_RESUME` | 3 | 101 | `MAINTENANCE,MACHINE_DOWNTIME,MACHINE_DOWNTIME` |
