# 111 — AMG-DM Dashboard User Guide

## 1. Starting the Dashboard Locally
```powershell
python -m src.dashboard.app
# or
uvicorn src.dashboard.app:app --host 127.0.0.1 --port 8501
```
Open `http://127.0.0.1:8501/` in any modern browser.

## 2. Step-by-Step Navigation Across All 10 Sections
1. **Factory Overview (`/`)**: Inspect fleet KPIs (`4` machines, `5` orders, `25` operations), GA makespan/utilization, and Phase 8 simulation metrics.
2. **Manufacturing Genome (`/genome`)**: Filter by entity type (`Machine`, `Product`, `Order`, `Operation`, `Process`, `Material`, `Tool`), inspect node attributes and edges, or switch to an order-route view (`O001`–`O005`).
3. **ML Predictions (`/ml`)**: Load a validated V1 operation preset or adjust numeric/categorical parameters and submit inference using saved Phase 10 Linear Regression artifacts. Note the transparent Phase 10 warning explaining why quality risk classification is marked unavailable.
4. **Scheduling (`/scheduling`)**: Switch among `FCFS`, `SPT`, `EDD`, `PRIORITY`, and `GA`, filter operations by machine/order/status, and hover Gantt bars for start/end times.
5. **NSGA-II Pareto (`/nsga2`)**: Inspect 4 multi-objective trade-off plots (`Makespan vs Cost`, `Makespan vs Energy`, `Makespan vs Tardiness`, `Cost vs Energy`) and compare pairs of non-dominated schedules (`PF01`–`PF14`).
6. **Disruptions (`/disruptions`)**: Inspect Phase 13 scenarios (`EXP01`–`EXP06`) or configure a live disruption (`MACHINE_BREAKDOWN`, `MACHINE_DOWNTIME`, `MAINTENANCE`, `PROCESSING_DELAY`) and policy (`PREEMPTIVE_RESUME`, `NON_PREEMPTIVE`, `RESTART`).
7. **Rescheduling (`/rescheduling`)**: Compare stored or live Full Rescheduling vs Graph-Guided Selective Schedule Repair side by side, including Gantt views, unfreeze expansion logs, and operation-by-operation explanations.
8. **Explainability (`/explainability`)**: Review ML feature weights (with causation disclaimer), Genome compatibility factors, disruption cascade chains, repaired vs preserved operations, and Pareto compromises.
9. **Research Experiments (`/experiments`)**: Inspect compatible cross-phase algorithm benchmarks and the live-computed **Central Research Hypothesis** verdict table.
10. **Reports (`/reports`)**: Export CSV, Markdown, HTML, and ReportLab PDF summaries across 7 research packs.
