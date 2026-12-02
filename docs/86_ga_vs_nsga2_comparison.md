# Phase 12 — Phase 11 GA vs Phase 12 NSGA-II Comparison

## 1. Fair Benchmark Conditions

Both algorithms executed on identical V1 entities (`5` orders, `25` ops, `4` machines), identical Genome constraints, identical `ml_selected` processing-time estimates, `population_size = 50`, `generations = 100`, `crossover_probability = 0.80`, and `mutation_probability = 0.15`.

---

## 2. Actual Comparison Table (`nsga2_ga_comparison.csv`)

| Algorithm / Selection | Seed | Pareto Count | Makespan (min) | Tardiness (min) | Cost (INR) | Energy (kWh) | Runtime (s) | Feasible |
| :--- | :---: | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `Phase 11 GA (Makespan-Only)` | `42` | 1 | 406.63 | 0.0 | 6643.24 | 103.574 | 5.1950 | `True` |
| `NSGA-II (Fastest Pareto Pick, PF01)` | `404` | 14 | **406.63** | 0.0 | **6485.63** | **100.695** | 9.8486 | `True` |
| `NSGA-II (Balanced Utopia Pick, PF10)` | `404` | 14 | 435.71 | 0.0 | 6414.26 | 99.180 | 9.8486 | `True` |
| `NSGA-II (Lowest Cost & Energy, PF14)` | `404` | 14 | 462.75 | 0.0 | **6385.70** | **98.575** | 9.8486 | `True` |

---

## 3. Research Interpretation (No Overclaiming)

1. **Same Top Speed, Strictly Lower Cost & Energy:** NSGA-II's fastest Pareto schedule (`PF01`, `406.63 min`) matched Phase 11 GA's best Makespan while cutting manufacturing cost by `157.61 INR` (`6643.24` -> `6485.63 INR`) and energy by `2.879 kWh` (`103.574` -> `100.695 kWh`), because Pareto pressure removes needlessly expensive machine choices once Makespan cannot shrink further.
2. **Continuous Trade-Off Options vs Single Choice:** Rather than locking the factory into one schedule, NSGA-II exposes `14` feasible trade-offs—letting operators trade `+56.12 min` Makespan (`406.63` -> `462.75`, still `22.13 min` faster than `FCFS`'s `484.88 min`) to save `99.93 INR` more cost (`6385.70 INR`) and `2.12 kWh` energy (`98.575 kWh`).
3. **Different Objectives & Runtime Trade-off:** Phase 11 GA focuses 100% of search budget on Makespan (~`5.2–6.7 s`), whereas NSGA-II runs $O(MN^2)$ non-dominated sorting and crowding distance across `100` combined generations (~`9.8–10.8 s`). Neither is universally "better" in every context—GA maximizes speed for single-objective focus, while NSGA-II is essential when balancing conflicting KPIs.
