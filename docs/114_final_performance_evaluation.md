# 114 — Final Performance Evaluation & Central Hypothesis Verdict

## 1. Machine Learning Evaluation (Phase 10 Approved Models)
From `artifacts/ml_models/model_registry.json` (`test` split, `n = 30`, V1 `150` total rows) & `artifacts/ml_models/selected/`:
- **Processing Time (`linear_regression`)**: Test `MAE = 3.4767 min`, `RMSE = 4.5917 min`, `R² = 0.935`, `MAPE = 10.6958%`.
- **Cost & Energy (`linear_regression`)**: Approved selected linear models integrated cleanly inside `PredictionService.from_selected()`.
- **Quality Risk (`quality_label`)**: **No reliable classifier selected** (`Test Precision = 0.0`, `Recall = 0.0`, `F1 = 0.0` across only `6` positive defects out of `150` observations). Marked explicitly unavailable in UI and reports.

## 2. Scheduling & Optimization Gains
- Switching from heuristic `FCFS` (`484.88 min`) to Phase 11 `GA` (`406.63 min`) reduces makespan by **16.14%** (`-78.25 min`) while eliminating tardiness (`0.0 min`) and raising utilization (`49.22% -> 58.52%`).
- Phase 12 NSGA-II (`14` rank-1 feasible solutions, mean normalized `HV = 0.3724`, `std = 0.000077`) expands decision support from single-objective `6485.63 INR` / `100.695 kWh` (`PF01`) down to `6385.70 INR` / `98.575 kWh` (`PF14`) on a smooth Pareto frontier.

## 3. Central Research Hypothesis Evaluation
> *"Can a graph-guided selective rescheduling framework improve manufacturing recovery after disruptions while reducing unnecessary schedule changes compared with traditional full rescheduling approaches?"*

**Verdict: Partially supported** (calculated strictly from `RESCH01`–`RESCH08` + `10` seeded trials):
1. **Feasibility**: `100%` parity (`8/8` scenarios, `10/10` multi-seed trials).
2. **Changed Operations**: Mean reduced (`14.75` vs `15.25`; up to `9.09%` reduction in `RESCH08`); machine reassignments cut by **53.8%** (`6` vs `13` total switches).
3. **Schedule Stability Index**: Improved (`0.41` vs `0.39`).
4. **Recovery Makespan**: Nearly tied (`444.69 min` vs Full `444.37 min`, both saving `~5.3–5.6 min` over No-Rescheduling `449.95 min`, while Selective beats Full across all 6 seeds in `RESCH06`: `429.54–431.27` vs `439.70–447.24 min`).
5. **Tardiness**: Tied at `0.0 min` (V1 due-date slack prevents late differentiation).
6. **Runtime**: Mean `1.16x` speedup (up to `1.31x` in `RESCH04`).
