# AMG-DM Phase 7 Baseline Scheduling Summary

| Schedule ID | Algorithm | Makespan (min) | Total Tardiness (min) | Tardy Orders | On-Time Orders | Utilization (%) | Total Cost (INR) | Total Energy (kWh) | Feasible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `SCH001` | `FCFS` | 471.53 | 0.0 | 0 | 5 | 53.52 | 7002.31 | 108.852 | `True` |
| `SCH002` | `SPT` | 874.64 | 403.39 | 2 | 3 | 28.43 | 7411.83 | 115.681 | `True` |
| `SCH003` | `EDD` | 740.93 | 0.0 | 0 | 5 | 33.61 | 7427.51 | 115.945 | `True` |
| `SCH004` | `PRIORITY` | 740.93 | 200.93 | 1 | 4 | 33.61 | 7427.51 | 115.945 | `True` |

> Different dispatching rules prioritize different objectives (e.g., EDD targets due dates while SPT targets shorter operations). None is universally superior across all scenarios.
