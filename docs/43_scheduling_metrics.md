# 43 — Scheduling Metrics Definitions

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 7 — Basic Flexible Job Shop Scheduling Engine  
> **Document Purpose:** Document exact mathematical definitions and units for every metric computed in [`metrics.py`](../src/scheduling/metrics.py).

---

## Metric Definitions

| Metric | Unit | Formula / Definition |
|---|---|---|
| **Makespan ($C_{\max}$)** | `min` | $\max_i(\text{end\_time}_i)$ across all scheduled operations. |
| **Total Completion Time** | `min` | $\sum_{j \in \text{Orders}} C_j$, where $C_j = \max_{i \in j}(\text{end\_time}_i)$ is the completion time of order $j$. |
| **Total Tardiness** | `min` | $\sum_{j \in \text{Orders}} \max(0,\; C_j - D_j)$, where $D_j$ is `due_time` of order $j$. |
| **Tardy Orders / On-Time Orders** | `count` | Number of orders with $C_j > D_j$ vs. $C_j \le D_j$. |
| **Machine Utilization** | `%` | $\frac{\sum_{m=1}^{M} \text{Busy}_m}{M \times C_{\max}} \times 100$, where $M$ is total factory machines (`4` in V1) and $C_{\max}$ is the common schedule horizon. |
| **Machine Idle Time** | `min` | $\sum_{m=1}^{M} (C_{\max} - \text{Busy}_m)$ across all $M$ machines. |
| **Total Cost** | `INR` | $\sum_i \text{hourly\_cost}(m_i) \times \frac{\text{processing\_time}_i}{60}$. |
| **Total Energy** | `kWh` | $\sum_i \text{power\_kw}(m_i) \times \frac{\text{processing\_time}_i}{60}$. |
| **Feasibility** | `bool` | Strictly mirrors `ScheduleValidationReport.is_feasible`. |
