# Phase 12 — Multi-Objective Decision Support Guide

## 1. Separating Optimization from Operational Choice

NSGA-II intentionally computes a **non-dominated Pareto front** without imposing arbitrary weights during evolution. Choosing a single deployable schedule from that front is a downstream **decision-maker preference problem** supported by `summarize_pareto_tradeoffs()` ([decision_support.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/nsga2/decision_support.py)).

---

## 2. Automated Trade-Off Profiles (`NSGA2_v1_S404`)

| Operational Profile | Selected ID | Makespan | Tardiness | Cost (INR) | Energy (kWh) | Decision Rule |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| **Rush / Throughput Mode** (`fastest_schedule`) | `NSGA2_v1_S404_PF01` | **406.63** | 0.0 | 6485.63 | 100.695 | Minimum Makespan, tie-broken by Cost & Energy |
| **Zero-Delay SLA Mode** (`lowest_tardiness_schedule`) | `NSGA2_v1_S404_PF01` | 406.63 | **0.0** | 6485.63 | 100.695 | Minimum Tardiness, tie-broken by Makespan & Cost |
| **Balanced Compromise** (`balanced_utopia_schedule`) | `NSGA2_v1_S404_PF10` | 435.71 | 0.0 | 6414.26 | 99.180 | Minimum min-max normalized Euclidean distance to ideal Pareto vector (`distance = 0.6570`) |
| **Budget / Cost-Saving Mode** (`lowest_cost_schedule`) | `NSGA2_v1_S404_PF14` | 462.75 | 0.0 | **6385.70** | 98.575 | Minimum INR Cost, tie-broken by Energy & Makespan |
| **Green / Sustainability Mode** (`lowest_energy_schedule`) | `NSGA2_v1_S404_PF14` | 462.75 | 0.0 | 6385.70 | **98.575** | Minimum kWh Energy, tie-broken by Cost & Makespan |

Every option satisfies 100% of precedence, capacity, release, and compatibility constraints with `5 / 5` orders completed ahead of due dates.
