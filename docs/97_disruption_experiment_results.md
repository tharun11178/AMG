# Phase 13 — Disruption Simulation Experimental Results (`v1`)

## 1. Executed Experiment Suite (`6` Scenarios on Validated `V1` Schedules)

| Experiment ID | Schedule | Policy | Disruptions Injected | Orig MS | Disr MS | MS +Δ (%) | Direct / Indirect / Unaff | Delayed Orders | Cost +Δ (INR) | Energy +Δ (kWh) | Valid |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :---: | ---: | ---: | ---: | :---: |
| `EXP01_BREAKDOWN_PREEMPTIVE` | `SCH_GA_S42` | `PREEMPTIVE_RESUME` | `E101` (`M01` breakdown `125..170`, `45m`) | 406.63 | 451.63 | +45.0 (+11.07%) | `1 / 12 / 12` | 4/5 | +0.0 | +0.0 | `True` |
| `EXP02_BREAKDOWN_NON_PREEMPTIVE` | `SCH_GA_S42` | `NON_PREEMPTIVE` | `E101` (`M01` breakdown `125..170` deferred `139.31..184.31`) | 406.63 | 451.63 | +45.0 (+11.07%) | `1 / 11 / 13` | 4/5 | +0.0 | +0.0 | `True` |
| `EXP03_BREAKDOWN_RESTART` | `SCH_GA_S42` | `RESTART` | `E101` (`M01` breakdown `125..170`, `5.0m` scrap rework) | 406.63 | **456.63** | +50.0 (+12.30%) | `1 / 12 / 12` | 4/5 | **+41.67** | **+0.6666** | `True` |
| `EXP04_MAINT_AND_DELAY` | `SCH_GA_S42` | `PREEMPTIVE_RESUME` | `M03` PM (`110..150`) + `O001-02` delay (`+22m`) | 406.63 | 425.04 | +18.41 (+4.53%) | `3 / 15 / 7` | 5/5 | **+165.00** | **+2.5666** | `True` |
| `EXP05_SYNTHETIC_RANDOM_S42_GA` | `SCH_GA_S42` | `PREEMPTIVE_RESUME` | `3` random breakdowns (`M02`, `M01`, `M04`, `seed=42`) | 406.63 | 437.40 | +30.77 (+7.57%) | `4 / 19 / 2` | 5/5 | +0.0 | +0.0 | `True` |
| `EXP06_SYNTHETIC_RANDOM_S101_NSGA2` | `NSGA2_v1_S404_PF01` | `PREEMPTIVE_RESUME` | `3` random maint/downtimes (`M01`x2, `M02`, `seed=101`) | 406.63 | 454.02 | +47.39 (+11.65%) | `3 / 11 / 11` | 4/5 | +0.0 | +0.0 | `True` |

---

## 2. Key Physical Findings

- **`NON_PREEMPTIVE` Shields Running Jobs (`EXP02`):** Letting `O005-01` finish cleanly reduced total affected operations (`12` vs `13`) and eliminated mid-operation preemption (`mean_op_delay = 21.6` vs `23.4` min).
- **`RESTART` Incurs Rework Cost & Energy (`EXP03`):** Discarding `5.0 min` of busy work on `M01` added `+5.0 min` Makespan, `+41.67 INR`, and `+0.6666 kWh`.
- **Justification for Phase 14 Selective Rescheduling:** In every disruption (`EXP01`–`EXP06`), between `2` and `13` operations remain completely **unaffected**, and static machine stagnation creates waiting gaps (`EXP05`: `+30.77` min delay hits `23/25` ops across fixed machines) that selective graph-guided rerouting in Phase 14 can repair!
