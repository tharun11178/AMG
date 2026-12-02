# Phase 11 — Schedule Decoding & Repair Mechanism

## 1. Active Precedence-Safe Decoder (`decoding.py`)

`decode_chromosome()` transforms a validated `ScheduleChromosome` into a concrete Phase 7 `BuiltSchedule` containing 25 `ScheduledOperation` placements:
1. Queries `precedence_manager.get_ready_operations(scheduled_end_times)` from Phase 7's Manufacturing Genome DAG to identify currently dispatchable operations.
2. Scans `chromosome.operation_sequence` left-to-right and selects the **first ready operation** (preventing premature scheduling even if a gene sequence has not been pre-sorted).
3. Computes `earliest_ready = precedence_manager.earliest_precedence_ready_time(op_id, release_time, scheduled_end_times)` ensuring strict compliance with both order `release_time` and all predecessor `end_time`s.
4. Assigns `machine_id = chromosome.machine_assignment[op_id]` after asserting compatibility (`compatibility_map[op_id]`).
5. Performs **gap-aware earliest-fit machine slot insertion (`_find_earliest_machine_slot`)**: scans existing `[busy_start, busy_end]` intervals on `machine_id` sorted chronologically to place `[start_time, start_time + duration]` into the earliest sufficiently wide idle gap `>= earliest_ready` without overlap.

---

## 2. Explicit Repair & Audit Logging (`repair.py`)

`repair_chromosome()` handles:
- **Unknown / Duplicate Operations**: Removes unknown and duplicate `operation_id` entries cleanly.
- **Missing Operations**: Appends omitted factory operations deterministically.
- **Machine Assignments**: Replaces missing or incompatible machines with a deterministic compatible machine (`sorted(compatibility_map[op_id])[0]`).
- **Topological Order**: Runs Kahn's priority-preserving topological sort using original gene indices to guarantee `predecessor < successor` everywhere in `operation_sequence`.
- **Unrepairable Defects**: Raises `ValueError` immediately if any operation has `0` compatible machines or the precedence graph contains a cycle—never silently hiding broken shop-floor structure.
- **Transparent Telemetry**: Every repair increments `repair_count` (recorded in `ga_experiment_results.csv` as `total_repairs_recorded`, e.g., `572` sequence-order topological adjustments across 5,000 mutated offspring in `seed=42`).
