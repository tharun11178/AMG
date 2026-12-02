# Phase 13 — Disruption Impact Metrics & Accounting Rules

Implemented in [impact_analyzer.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/disruptions/impact_analyzer.py).

## 1. Metric Definitions & Anti-Double-Counting Guarantees

1. **Scheduling Impact:**
   - `makespan_increase = disrupted_makespan - original_makespan` (minutes)
   - `tardiness_increase = disrupted_total_tardiness - original_total_tardiness` (minutes)
   - Direct vs Indirect vs Unaffected operation counts; delayed orders & newly tardy orders.
2. **Machine Utilization & Outage Breakdown:**
   - Disrupted utilization divides active `accumulated_busy_time` over the extended disrupted Makespan horizon.
   - Partitioned strictly into mutually exclusive timers: `accumulated_idle_time`, `accumulated_busy_time`, `accumulated_downtime` (`OFFLINE`), `accumulated_maintenance_time` (`MAINTENANCE`), and `accumulated_recovery_time` (`RECOVERING`).
3. **Estimated Cost (`INR`) & Energy (`kWh`) Without Double Counting:**
   - Calculated from active machine busy time: $\text{Cost} = \sum_m \text{hourly\_cost}_m \times (\text{busy}_m / 60)$ and $\text{Energy} = \sum_m \text{power\_kw}_m \times (\text{busy}_m / 60)$.
   - Under `PREEMPTIVE_RESUME` and `NON_PREEMPTIVE`, machine idle time during breakdown does **not** add spurious active machining cost/energy (`cost_delta = 0.0`, `energy_delta = 0.0`).
   - Under `RESTART`, scrapped partial work (`wasted_rework_busy_time = 5.0 min`) genuinely increments busy hours (`+41.67 INR`, `+0.6666 kWh`), and under `PROCESSING_DELAY` (`+22.0 min` on `M02`), longer machining increases busy hours (`+165.0 INR`, `+2.5666 kWh`).
