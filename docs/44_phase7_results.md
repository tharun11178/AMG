# 44 — Phase 7 Baseline Scheduling Results (`v1`)

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 7 — Basic Flexible Job Shop Scheduling Engine  
> **Document Purpose:** Present observed V1 scheduling results, validation outcomes, Gantt chart artifacts, and `pytest` verification.

---

## 1. Baseline Algorithm Comparison (`v1`, `earliest_completion_time`)

Command executed: `python -m src.scheduling.scheduler --version v1`

| Schedule ID | Algorithm | Makespan (`min`) | Total Tardiness (`min`) | Tardy / On-Time Orders | Machine Utilization | Total Cost (`INR`) | Total Energy (`kWh`) | Fallbacks | Feasible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `SCH001` | `FCFS` | `471.53` | `0.00` | `0 / 5` | `53.52%` | `₹7,002.31` | `108.852` | `0` | `True` |
| `SCH002` | `SPT` | `874.64` | `403.39` | `2 / 3` | `28.43%` | `₹7,411.83` | `115.681` | `1` | `True` |
| `SCH003` | `EDD` | `740.93` | `0.00` | `0 / 5` | `33.61%` | `₹7,427.51` | `115.945` | `1` | `True` |
| `SCH004` | `PRIORITY` | `740.93` | `200.93` | `1 / 4` | `33.61%` | `₹7,427.51` | `115.945` | `1` | `True` |

### Interpretation
- All four baseline heuristics produced **100% feasible** schedules (`25/25` operations scheduled, `0` validation errors).
- On V1 (`O001`–`O005`), greedy `SPT` prioritized short operations early and postponed longer critical-path steps, yielding higher makespan (`874.64 min`) and `403.39 min` tardiness.
- `EDD` achieved `0.00 min` tardiness (`5/5` orders on time) by focusing on due dates, while `FCFS` happened to balance machine loading well (`471.53 min` makespan, `53.52%` utilization, `0` fallbacks).
- Because simple dispatching rules cannot look ahead globally, **Phases 11–12** will introduce **GA** and **NSGA-II** optimization to explore multi-objective trade-offs systematically.

---

## 2. Exported Artifacts & Gantt Visualizations

- **Schedule Tables (`data/processed/schedules/v1/`):**
  - `schedules.csv` (Phase 3 schema-compliant, `4` rows)
  - `schedule_operations.csv` (Phase 3 schema-compliant, `100` rows)
  - `schedule_operations_detailed.csv` (`100` rows with durations, setup times, and estimation provenance)
  - `schedule_metrics.csv`, `schedule_validation_report.csv`, `algorithm_comparison.csv`
- **Reports & Gantt Charts (`data/reports/scheduling/`):**
  - `scheduling_summary.md`, `algorithm_comparison.json`, `schedule_validation_details.json`
  - `gantt_FCFS.png`, `gantt_SPT.png`, `gantt_EDD.png`, `gantt_PRIORITY.png`

---

## 3. Automated Test Verification (`pytest`)

Command executed: `python -m pytest tests/scheduling tests/manufacturing_genome tests/data_validation tests/data_generation -v`  
Observed result: **`32 passed in 9.25s`** (`5` new Phase 7 unit & integration tests + `27` prior Phase 4–6 tests).
