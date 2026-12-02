# 26 — Validation Rules Specification

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 5 — Data Cleaning & Validation  
> **Document Purpose:** Catalog every missing-value, duplicate, type, range, referential-integrity, and manufacturing-logic rule enforced in Phase 5 (aligned with Phase 3 schemas).

---

## 1. Type, Pattern & Enum Rules (`type_validation.py`)
- All IDs must be strings matching Phase 3 regex patterns (`^M[0-9]{2,3}$`, `^PRD[0-9]{3}$`, `^PRC[0-9]{3}$`, `^MAT[0-9]{3}$`, `^T[0-9]{3}$`, `^O[0-9]{3,5}$`, `^O[0-9]{3,5}-[0-9]{2}$`, `^SC[0-9]{3,5}$`, `^OBS[0-9]{3,8}$`, `^E[0-9]{3,5}$`).
- `quantity`, `batch_size`, `complexity`, `operation_complexity`, `sequence_number`, `priority`, `quality_label`, `machine_age`, and `capability_level` must parse cleanly as integers (strings like `"twenty"` fail loudly).
- `speed_factor`, `hourly_cost`, `power_kw`, `processing_time`, `cost`, `energy_kwh`, `setup_time`, `tool_condition`, `machine_workload`, `hardness`, `release_time`, `due_time`, `start_time`, and `duration` must parse as finite floating-point numbers.
- `compatible` must be a valid boolean (`true`/`false`/`1`/`0`).
- Categorical enums (`machine_type`, `status`, `process_name`, `unit`, `order_status`, `event_type`, `severity`) must match Phase 3 JSON Schemas.

## 2. Range Rules (`range_validation.py`)
- `quantity > 0`, `batch_size > 0`, `processing_time > 0`, `speed_factor > 0` (`[0.2, 3.0]`), `hardness > 0`, `weight_kg > 0`, `density > 0`.
- `setup_time >= 0`, `release_time >= 0`, `due_time >= release_time`, `start_time >= 0`, `duration >= 0`, `cost >= 0`, `hourly_cost >= 0`, `unit_cost >= 0`, `energy_kwh >= 0`, `power_kw >= 0`, `machine_age >= 0`.
- Bounded scales: `complexity` & `operation_complexity` in `1..5`; `priority` in `1..5`; `tool_condition` / `condition_score` / `compatibility_score` / `machine_workload` in `[0.0, 1.0]`; `reliability` / `availability` in `(0.0, 1.0]`; `capability_level` in `0..3`; `quality_label` in `{0, 1}`.
- Compatibility consistency: `compatible == False` requires `compatibility_score == 0.0`; `compatible == True` requires `compatibility_score > 0.0`.

## 3. Referential Integrity Rules (`referential_integrity.py`)
- `products.material_id` → `materials.material_id`
- `tools.compatible_process` → `processes.process_id`
- `orders.product_id` → `products.product_id`
- `operations.order_id` → `orders.order_id`
- `operations.process_id` → `processes.process_id`
- `operations.required_tool_id` → `tools.tool_id` *(nullable)*
- `operation_precedence.(predecessor_operation_id, successor_operation_id)` → `operations.operation_id`
- `operation_machine_compatibility.operation_id` → `operations.operation_id` and `.machine_id` → `machines.machine_id`
- `observations.(operation_id, machine_id, process_id, product_id, material_id)` → parent tables
- `machine_events.machine_id` → `machines.machine_id` *(nullable only for `MATERIAL_DELAY`)*
- Optional schedule/simulation tables (`schedules`, `schedule_operations`, `simulation_runs`, `experiment_results`) validated automatically if present.

## 4. Manufacturing Logic Rules (`manufacturing_validation.py`)
1. Every order has operations (`4–8` in V1) with contiguous sequence numbers `1..N`.
2. `operations.quantity` and `batch_size` never exceed parent `orders.quantity`.
3. `operation_precedence` contains zero self-loops, zero cross-order edges, and zero cycles (verified as a **DAG** via Kahn's topological sort, or `networkx.simple_cycles` when available).
4. Every operation has `>= 1` compatible machine, and all `compatible=True` rows align with `PROCESS_MACHINE_CAPABILITIES`.
5. Every row in `observations.csv` matches the `process_id`, `product_id`, `material_id`, and `machine_type` of its parent entities and uses a compatible `(operation_id, machine_id)` pair.
6. Non-`MATERIAL_DELAY` events in `machine_events.csv` must specify a valid `machine_id` with nonnegative `start_time` and `duration`.
