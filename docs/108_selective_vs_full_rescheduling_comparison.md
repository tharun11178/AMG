# 108 — Selective vs Full Rescheduling Comparison Analysis

## 1. Scientific Evaluation of the Research Hypothesis
**Research Question**: *"Can a graph-guided selective rescheduling framework improve manufacturing recovery after disruptions while reducing unnecessary schedule changes compared with traditional full rescheduling approaches?"*

Based on the controlled empirical suite (`RESCH01`–`RESCH08` plus 10 multi-seed runs), the answer is **yes — with important structural nuances exposed by bottleneck density**:

1. **Both outperform passive execution recovery**: Compared to passive No-Rescheduling (`449.95 min` mean makespan), active repair cuts mean makespan (`444.37 min` Full, `444.69 min` Selective) — e.g., recovering `-21.37 min` (`468.76 -> 447.39 min`) in heavy cascade `RESCH08` and `-14.31 min` (`451.63 -> 437.32 min`) in `RESCH02`.
2. **Graph-Guided Selective Repair reduces shop-floor nervousness & machine tooling changes**:
   - Reduces total machine reassignments across the 8 scenarios (`6` total in Selective vs `13` in Full — **53.8% fewer machine switches**), avoiding costly fixture transfers and setup confusion.
   - Reduces total changed operations in `RESCH01`, `RESCH03` (`13` vs `14`), and `RESCH08` (`20` vs `22`), raising mean Stability Index from `0.39` to `0.41`.
   - Ties or improves Full Makespan in `RESCH02` (`437.32 == 437.32`), `RESCH04` (`454.48 == 454.48`), `RESCH05` (`425.04 == 425.04`), and beats Full across all 6 tested seeds in multi-breakdown `RESCH06` (`430.98` vs `439.70`).
3. **Why Naive Freezing Fails & Why Controlled Expansion Matters**:
   - In early debugging, strictly locking all initially unaffected operations without bottleneck barrier expansion caused `RESCH01` selective makespan to degrade to `530.63 min` (`+81.5 min` penalty) because bottleneck `M01` (`44%` of operations) could not reorder past frozen downstream slots.
   - Controlled conflict-driven unfreezing (`repair_set_builder.py`) resolves precedence and machine-barrier collisions cleanly in `1–3` rounds, eliminating that `530.63 min` pathology completely while retaining frozen locks wherever genuine isolation holds (`3–7` ops in single/mid disruptions).
4. **Honest Trade-Off Boundary**:
   - Full Rescheduling retains a small `+0.56%` to `+1.67%` makespan edge (`449.13` vs `451.63–456.63`) on `RESCH01`/`RESCH03` because relaxing all `3` extra frozen anchors slightly expands timing degrees of freedom.
   - Under dense early cascades hitting multiple machines (`RESCH05`, `RESCH06`), controlled expansion must unfreeze `14–15` operations for feasibility/compactness, naturally narrowing the operation-change gap toward Full Rescheduling.
