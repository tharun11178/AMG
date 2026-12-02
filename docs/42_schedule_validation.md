# 42 — Independent Schedule Validation

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 7 — Basic Flexible Job Shop Scheduling Engine  
> **Document Purpose:** Document the independent deterministic validator implemented in [`schedule_validator.py`](../src/scheduling/schedule_validator.py).

---

## 1. Why Independent Validation Matters

A scheduling heuristic must **never** be trusted solely because it ran without crashing. `validate_schedule()` acts as an independent referee checking the final `ScheduledOperation` list from scratch against raw factory constraints:

1. **Operation Completeness:** Every operation in `operations.csv` is scheduled; missing or unexpected operations trigger an error.
2. **Duplicate Detection:** Any `operation_id` appearing more than once triggers an error.
3. **Machine Compatibility:** Every `(operation_id, machine_id)` must belong to the compatible machine set (`compatible == True`).
4. **Operation Precedence:** For every `(predecessor, successor)` edge—including multi-predecessor join nodes—`successor.start_time >= predecessor.end_time - 1e-5`.
5. **Machine Capacity (No Overlap):** Intervals sorted by `(start_time, end_time)` on each machine satisfy `prev.end_time <= next.start_time + 1e-5`.
6. **Order Release Time:** `op.start_time >= order.release_time - 1e-5`.
7. **Processing Duration Consistency:** `processing_time > 0` and `|(end_time - start_time) - processing_time| <= 1e-3`.
8. **Valid Timestamps:** `start_time >= 0` and `end_time > start_time`.

---

## 2. Classification

- **Errors (`is_feasible = False`):** Any constraint violation above.
- **Warnings:** Non-fatal notices (e.g., an operation used a `deterministic_fallback` duration).
- **Info:** Operation counts, machine usage counts, precedence edge count checked, and fallback count.
