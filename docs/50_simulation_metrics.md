# 50 — Simulation Metrics & Output Schema

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 8 — Factory Simulation & Execution Environment  
> **Document Purpose:** Document mathematical definitions for all Phase 8 metrics and CSV output schema alignment.

---

## 1. Metric Definitions (`simulation_metrics.py`)

| Metric | Unit | Formula / Definition |
|---|---|---|
| **Makespan ($C_{\max}$)** | `min` | $\max_i(\text{actual\_end\_time}_i)$ |
| **Machine Busy Time** | `min` | Sum of actual durations executed on machine $m$ |
| **Machine Idle Time** | `min` | $C_{\max} - \text{Busy}_m$ (invariant: $\text{Busy}_m + \text{Idle}_m = C_{\max}$) |
| **Average Machine Utilization** | `%` | $\frac{\sum_{m=1}^{M} \text{Busy}_m}{M \times C_{\max}} \times 100$ (horizon denominator = $C_{\max}$) |
| **Order Completion Time ($C_j$)** | `min` | Timestamp when the final operation of order $j$ completes |
| **Total Tardiness** | `min` | $\sum_j \max(0,\; C_j - D_j)$ |
| **Throughput** | `orders` | Number of orders reaching `COMPLETED` during the simulation |
| **Mean / Max Waiting Time** | `min` | Average and maximum `actual_start_time - ready_time` across all operations |
| **Plan-vs-Actual Deviation** | `min` | Mean $| \text{actual} - \text{planned} |$ for start and completion times |

## 2. Output Files & Phase 3 Schema Compliance

- `data/processed/simulation/v1/simulation_runs.csv` matches the exact 8 columns of `data/schemas/simulation_runs_schema.json` (`simulation_id`, `scenario_id`, `schedule_id`, `random_seed`, `data_provenance`, `simulation_start`, `simulation_end`, `status`).
- Companion outputs under `data/processed/simulation/v1/`: `simulation_events.csv`, `operation_execution.csv`, `machine_state_history.csv`, `order_progress.csv`, and `simulation_metrics.csv`.
