# Consolidated Phase 15 Research & Hypothesis Report
- **Project**: AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing
- **Dataset**: `v1` | **Generated**: `2026-12-02T07:53:03Z`

## Summary Findings
- Research Question: Can a graph-guided selective rescheduling framework improve manufacturing recovery after disruptions while reducing unnecessary schedule changes compared with traditional full rescheduling approaches?
- Verdict: Partially supported
- Rationale: Partially supported by controlled experiments: Selective maintains 100% feasibility, improves mean stability (0.410 vs 0.390), cuts machine reassignments in half (6 vs 13), achieves competitive mean makespan (444.69 vs Full 444.37 min and No-Resched 449.95 min), and runs 1.17x faster. However, full support is tempered because dense early cascades on bottleneck M01 force controlled expansion, and Full retains a slight makespan edge in RESCH01/RESCH03 while V1 tardiness saturates at 0.0 across both methods.
- - 1. Schedule Feasibility: Parity (100%) (Every scenario satisfies Phase 7 precedence/capacity + Phase 14 outage/frozen constraints.)
- - 2. Changed Operations: Improved (Selective reduced changes in 3/8 scenarios (tied 5/8) and cut machine reassignments by 53.8%.)
- - 3. Schedule Stability Index: Improved (Higher mean stability (+0.020); bounded on dense bottleneck cascades where controlled expansion must unfreeze shared M01 queues.)
- - 4. Recovery Makespan: Competitive (within 0.1% of Full; beats No-Resched) (Selective improved over passive No-Resched by 5.26 min and matched/beat Full in 4/8 scenarios (+0.31 min mean gap vs Full).)
- - 5. Total Tardiness: Parity (Zero Tardiness) (Both recovered all orders before V1 due times (0 tardy orders); tardiness slack in V1 limits differentiation on tardiness alone.)
- - 6. Rescheduling Runtime: Faster on average (Selective ran faster in 6/8 runs (mean speedup 1.17x).)

| experiment_id | scenario_id | interruption_policy | rescheduling_time | full_feasible | selective_feasible | makespan_original | makespan_no_resched_disrupted | makespan_full | makespan_selective |
|---|---|---|---|---|---|---|---|---|---|
| RESCH01_M01_BREAKDOWN_PREEMPT | SC001 | PREEMPTIVE_RESUME | 125.0 | True | True | 406.63 | 451.63 | 449.13 | 451.63 |
| RESCH02_M01_BREAKDOWN_NONPREEMPT | SC001 | NON_PREEMPTIVE | 125.0 | True | True | 406.63 | 451.63 | 437.32 | 437.32 |
| RESCH03_M01_BREAKDOWN_RESTART | SC001 | RESTART | 125.0 | True | True | 406.63 | 456.63 | 449.13 | 456.63 |
| RESCH04_M04_DOWNTIME_LATE | SC001 | PREEMPTIVE_RESUME | 265.0 | True | True | 406.63 | 454.48 | 454.48 | 454.48 |
| RESCH05_MAINT_AND_DELAY | SC001 | PREEMPTIVE_RESUME | 24.23 | True | True | 406.63 | 425.04 | 425.04 | 425.04 |
| RESCH06_RANDOM_S42_GA | SC001 | PREEMPTIVE_RESUME | 46.99 | True | True | 406.63 | 437.4 | 439.7 | 430.98 |
| RESCH07_RANDOM_S101_NSGA2 | SC001 | PREEMPTIVE_RESUME | 55.48 | True | True | 406.63 | 454.02 | 453.06 | 454.02 |
| RESCH08_HEAVY_EARLY_CASCADE | SC001 | PREEMPTIVE_RESUME | 35.0 | True | True | 406.63 | 468.76 | 447.11 | 447.39 |

## Assumptions
- Synthetic Flexible Job Shop (4 machines M01-M04, 5 orders O001-O005, 25 operations).
- ML regression targets use Phase 10 selected LinearRegression models calibrated on V1 (n=150).
- Operation reassignment incurs full destination ML duration; preemption assumes PREEMPTIVE_RESUME unless specified.

## Limitations
- Synthetic benchmark scale limits statistical generalization to noisy high-volume industrial plants.
- No reliable V1 quality defect classifier cleared Phase 10 acceptance thresholds (only 6 defect rows in V1).
- V1 order due windows create 0.0 tardiness across optimized & recovered runs, narrowing tardiness discrimination.