# Phase 12 — Objective Function Definitions

All four objectives in `compute_independent_objectives()` ([objective_evaluator.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/nsga2/objective_evaluator.py)) are **minimization** objectives evaluated independently without weighted summation:

| # | Objective | Unit | Mathematical Definition | Scope & Assumptions |
| :---: | :--- | :---: | :--- | :--- |
| 1 | **Makespan** | `minutes` | $\max_{i \in \mathcal{O}} \text{end\_time}_i$ | Completion time of the last finishing operation across all orders (`O001`–`O005`). |
| 2 | **Total Tardiness** | `minutes` | $\sum_{o \in \mathcal{J}} \max(0, C_o - d_o)$ | $C_o = \max_{i \in o} \text{end\_time}_i$; $d_o$ is order `due_time`. Strictly checks order delivery delays. |
| 3 | **Total Manufacturing Cost** | `INR` | $\sum_{i \in \mathcal{O}} \text{hourly\_cost}(m_i) \times \frac{\text{proc\_time}_i}{60}$ | Matches Phase 7/8/11 cost formula identically. `proc_time_i` already includes predicted setup + machining slot duration, preventing double counting. |
| 4 | **Total Energy Consumption** | `kWh` | $\sum_{i \in \mathcal{O}} \text{power\_kw}(m_i) \times \frac{\text{proc\_time}_i}{60}$ | Active processing-slot electrical energy consumption (`kWh`) consistent with Phase 7/8/11 (`metrics.py`); idle machine standby power is excluded. |

Every vector is validated for finiteness (`not NaN`, `not Inf`) and non-negativity (`>= 0.0`).
