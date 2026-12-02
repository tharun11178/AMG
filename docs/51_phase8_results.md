# 51 — Phase 8 Simulation Results (`v1`)

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 8 — Factory Simulation & Execution Environment  
> **Document Purpose:** Present observed Phase 8 simulation metrics, per-machine utilization breakdown, generated artifacts, and `pytest` verification.

---

## 1. Observed Simulation Results (`v1`, `seed = 42`)

Command executed: `python -m src.simulation.simulation_engine --version v1`

| Sim ID | Schedule | Algorithm | Ops Executed | Orders Completed | Makespan (`min`) | Tardiness (`min`) | Avg Util (`%`) | Total Busy (`min`) | Total Idle (`min`) | Mean Wait (`min`) | Max Wait (`min`) | Mean Dev (`min`) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `SIM001` | `SCH001` | `FCFS` | `25` | `5` | `471.53` | `0.00` | `53.52%` | `1009.45` | `876.67` | `16.90` | `61.40` | `0.00` |
| `SIM002` | `SCH002` | `SPT` | `25` | `5` | `874.64` | `403.39` | `28.43%` | `994.53` | `2504.03` | `67.36` | `508.77` | `0.00` |
| `SIM003` | `SCH003` | `EDD` | `25` | `5` | `740.93` | `0.00` | `33.61%` | `996.02` | `1967.70` | `44.31` | `259.78` | `0.00` |
| `SIM004` | `SCH004` | `PRIORITY` | `25` | `5` | `740.93` | `200.93` | `33.61%` | `996.02` | `1967.70` | `58.59` | `456.73` | `0.00` |

### Per-Machine Breakdown for `SIM001` (`SCH001` — `FCFS`, Horizon = `471.53 min`)

| Machine | Busy Time (`min`) | Idle Time (`min`) | Utilization (`%`) |
|---|---:|---:|---:|
| `M01` | `381.88` | `89.65` | `80.99%` |
| `M02` | `242.72` | `228.81` | `51.47%` |
| `M03` | `147.23` | `324.30` | `31.22%` |
| `M04` | `237.62` | `233.91` | `50.39%` |

*(Mathematical check: `381.88 + 89.65 = 471.53`, and `1009.45 + 876.67 = 1886.12 = 4 × 471.53`.)*

---

## 2. Generated Files & Visualizations

- **Data (`data/processed/simulation/v1/`):** `simulation_runs.csv`, `simulation_events.csv`, `operation_execution.csv`, `machine_state_history.csv`, `order_progress.csv`, `simulation_metrics.csv`
- **Reports (`data/reports/simulation/`):** `simulation_summary.md`, `simulation_report.json`, `execution_logs_summary.json`
- **Visualizations (`artifacts/simulation/`):** `execution_timeline_SCH001.png`, `machine_utilization_comparison.png`, `order_progress_SCH001.png`

---

## 3. Automated Test Results (`pytest`)

Command executed: `python -m pytest tests/simulation tests/scheduling tests/manufacturing_genome tests/data_validation tests/data_generation -v`  
Observed result: **`38 passed in 8.30s`** (`6` new Phase 8 unit & integration tests + `32` prior Phase 4–7 tests).
