# 106 — Schedule Stability and Change Metrics

## 1. Operation Change Audit (`schedule_change_analyzer.py`)
Each operation `i` in the post-disruption schedule is compared to the baseline pre-disruption schedule:
- `machine_changed = (new_machine_id != old_machine_id)`
- `start_time_changed = |new_start - old_start| > 1e-3`
- `end_time_changed = |new_end - old_end| > 1e-3`
- `moved_operation = machine_changed OR start_time_changed OR end_time_changed`

## 2. Stability & Deviation Equations (`schedule_stability.py`)
Let $N$ be total factory operations (`25`), $M_{\text{chg}}$ the count of `moved_operation`, $M_{\text{mach}}$ machine reassignments, and $\Delta s_i = \text{new\_start}_i - \text{old\_start}_i$:
- **Operation Change Rate**: $\text{OCR} = \frac{M_{\text{chg}}}{N} \in [0, 1]$
- **Schedule Stability Index**: $\text{SSI} = 1 - \text{OCR} \in [0, 1]$ (higher implies lower shop-floor nervousness)
- **Machine Reassignment Rate**: $\text{MRR} = \frac{M_{\text{mach}}}{N}$
- **Mean Absolute Start Shift**: $\frac{1}{N}\sum_{i=1}^N |\Delta s_i|$
- **RMS Start Shift**: $\sqrt{\frac{1}{N}\sum_{i=1}^N \Delta s_i^2}$
- **Changed Operations Reduction %**: $\frac{M_{\text{chg,Full}} - M_{\text{chg,Selective}}}{M_{\text{chg,Full}}} \times 100\%$
