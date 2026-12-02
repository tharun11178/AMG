# 13 — Module Interface Contracts

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 2 — System Architecture & Data Schema  
> **Document Purpose:** Define explicit input/output contracts, validation expectations, and error-handling behavior between all core AMG-DM modules so components integrate cleanly across Phases 3–15.

> [!NOTE]
> These contracts specify **conceptual data shapes and rules** (no Python code is implemented in Phase 2). Exact Python dataclasses / Pydantic models will be implemented starting in Phase 3–5.

---

## 1. Data Loader (Data Ingestion)
- **Required Inputs:**
  - `dataset_paths`: Mapping of entity names (`products`, `orders`, `machines`, `processes`, `materials`, `tools`, `operations`, `precedence`, `compatibility`, `observations`) to valid CSV/JSON file paths.
- **Optional Inputs:**
  - `config_path`: Path to factory YAML/JSON configuration.
  - `encoding`: File encoding (default `utf-8`).
- **Output Format:**
  - `RawDatasetBundle`: Dictionary/container mapping each entity name to a raw `pandas.DataFrame`, plus `metadata` (`source_paths`, `load_timestamp`).
- **Validation Requirements:**
  - Every required file path must exist and be non-empty.
  - Required top-level headers must be present.
- **Error Handling:**
  - Missing file or unreadable format raises `FileNotFoundError` / `DataLoadError` immediately with the exact failing path (never returns empty silent tables).

---

## 2. Validator (Data Validation & Processing)
- **Required Inputs:**
  - `raw_datasets`: `RawDatasetBundle` from Data Loader.
  - `schema_spec`: Schema definitions and unit rules from `data/schemas/`.
- **Optional Inputs:**
  - `strict_mode`: Boolean (default `True`; fails on any referential or constraint error).
- **Output Format:**
  - `ValidationResult`:
    - `is_valid` (bool)
    - `errors` (list of structured error items: `table`, `row_id`, `field`, `message`)
    - `warnings` (list of non-fatal warnings)
    - `validated_datasets` (normalized `DataFrame`s ready for SQLite if `is_valid=True`, else `None`)
- **Validation Requirements:**
  - Check primary key uniqueness, foreign key integrity, nonnegative durations/costs/power, `due_time_min > release_time_min`, and DAG acyclicity on `Operation_Precedence`.
- **Error Handling:**
  - Never silently drop invalid records. If `is_valid=False`, return complete error report and halt SQLite write.

---

## 3. Graph Builder (Manufacturing Genome)
- **Required Inputs:**
  - Validated master tables (`products`, `orders`, `operations`, `processes`, `machines`, `materials`, `tools`, `operation_precedence`, `machine_process_capabilities`, `operation_machine_compatibility`).
- **Optional Inputs:**
  - `schedule`: Current `Schedule` + `Schedule_Operations` (adds `Schedule` nodes and `OPERATION_ASSIGNED_TO_MACHINE` edges).
  - `events`: Active `Machine_Events` (adds `Event` nodes and `MACHINE_AFFECTED_BY_EVENT` edges).
- **Output Format:**
  - `ManufacturingGenome`: `NetworkX` directed multi-relational graph (`DiGraph` / `MultiDiGraph`) with typed node attributes and edge labels.
- **Validation Requirements:**
  - Every `Operation` node must have at least one outgoing `OPERATION_REQUIRES_PROCESS` edge and at least one compatible machine path (unless flagged provisional).
  - Precedence subgraph must contain zero cycles.
- **Error Handling:**
  - Raises `GraphBuildError` if orphan nodes or missing compatibility links make a scheduled operation unreachable.

---

## 4. Prediction Engine (ML Prediction)
- **Required Inputs:**
  - **Inference mode:** Feature table of candidate `(operation_id, machine_id, order/product/material attributes, current tool_condition, machine_workload)` + trained model identifier.
  - **Training mode:** Validated `Observations` joined with static entity attributes (strictly excluding post-execution targets from input features).
- **Optional Inputs:**
  - `target_names`: Subset of `["processing_time_min", "cost_inr", "energy_kwh", "quality_risk"]` (default: all four).
- **Output Format:**
  - `PredictionResult`: Table keyed by `(operation_id, machine_id)` containing `predicted_time_min`, `predicted_cost_inr`, `predicted_energy_kwh`, `predicted_quality_risk`, and `model_version`.
- **Validation Requirements:**
  - All required pre-execution features present and non-null; no target leakage columns in input feature list.
  - Predicted duration, cost, and energy must be `>= 0` (strictly `> 0` for active machining).
- **Error Handling:**
  - Missing features or unknown model ID raises `PredictionInputError`; out-of-range predictions trigger explicit warning or fallback to nominal physics formula (`hourly_cost * time/60`).

---

## 5. Scheduler (Scheduling Engine)
- **Required Inputs:**
  - `orders`, `operations`, `operation_precedence`, `machines`, `operation_machine_compatibility`, `materials` (availability), and predicted/nominal `(operation_id, machine_id)` durations/costs.
- **Optional Inputs:**
  - `heuristic`: `"fifo"` | `"spt"` | `"edd"` (default `"edd"` — Earliest Due Date).
  - `horizon_limit_min`: Optional upper time bound for reporting.
- **Output Format:**
  - `Schedule`: Header metadata (`schedule_id`, `schedule_type`, `algorithm`, planned KPIs) + list of `Schedule_Operations` (`operation_id`, `machine_id`, `start_time_min`, `end_time_min`, `status="Planned"`, `is_locked=0`).
- **Validation Requirements:**
  - Must cover 100% of uncompleted operations and obey all 12 Phase 1 constraints.
- **Error Handling:**
  - Raises `SchedulingInfeasibleError` with bottleneck diagnostics if no compatible machine exists for an operation.

---

## 6. Optimizer (Optimization Engine)
- **Required Inputs:**
  - Problem context (operations, precedence, compatibility, predictions) + initial feasible `Schedule` (or population seed).
  - `objectives`: List of target objectives (e.g., `["makespan_min", "tardiness_min", "cost_inr", "energy_kwh"]`).
  - `algorithm`: `"ga"` or `"nsga2"`.
- **Optional Inputs:**
  - `random_seed` (int, explicit for reproducibility), `population_size`, `n_generations`, `time_budget_sec`.
- **Output Format:**
  - For **GA:** Single best feasible `Schedule` + convergence history.
  - For **NSGA-II:** List of non-dominated Pareto-optimal `Schedule` objects + objective matrix + convergence log.
- **Validation Requirements:**
  - Every returned schedule must pass the independent **Schedule Validator** before being emitted.
- **Error Handling:**
  - If optimization fails to improve or yields invalid chromosomes, log warning and return the best validated seed schedule (**Principle 9: Fallback**).

---

## 7. Simulator (Factory Simulation)
- **Required Inputs:**
  - Validated initial `Schedule`, factory configuration (`Machines`, `Tools`, `Materials`), `random_seed`.
- **Optional Inputs:**
  - `disruption_events`: Predefined `Machine_Events` list or stochastic Disruption Engine config.
  - `rescheduling_callback`: Callable hook (Selective Rescheduler or Full Rescheduler) invoked when a disruption occurs.
- **Output Format:**
  - `SimulationOutput`:
    - `simulation_run` record (`simulation_id`, `random_seed`, `data_source_type`, start/end times, `status`)
    - `execution_trace`: Timestamped state transitions of machines and operations
    - `actual_observations`: Simulated actual `Observations` (distinct from planned predictions)
    - `final_schedule`: Actual executed `Schedule`
- **Validation Requirements:**
  - Initial `Schedule` must have `is_feasible = True` from Schedule Validator before simulation starts.
  - `random_seed` must be explicitly provided.
- **Error Handling:**
  - Aborts cleanly and marks `Simulation_Runs.status = "Failed"` with traceback if an invalid schedule or unresolvable deadlock occurs.

---

## 8. Impact Analyzer (Impact Analysis)
- **Required Inputs:**
  - `current_schedule`: Active `Schedule` + `Schedule_Operations` at `t_disruption`.
  - `genome`: `ManufacturingGenome` (`NetworkX` graph) updated with current assignments.
  - `disruption_event`: `Machine_Events` payload (`event_type`, `machine_id`/target, `start_time_min`, `duration_min`).
- **Optional Inputs:**
  - `scope_level`: Integer hop expansion depth (`0` = direct + precedence cascade only; `1, 2, ...` = wider neighborhood).
- **Output Format:**
  - `ImpactReport`:
    - `completed_ops` (immutable, `end_time <= t_disruption`)
    - `directly_affected_ops` (e.g., interrupted or queued on failed `M01`)
    - `indirectly_affected_ops` (downstream precedence / blocked ops)
    - `affected_operation_set` (union eligible for repair at current `scope_level`)
    - `locked_operation_set` (unaffected operations frozen from modification)
    - `explanation_trace` (human-readable graph paths explaining why each op is included)
- **Validation Requirements:**
  - `completed_ops`, `affected_operation_set`, and `locked_operation_set` must be mutually exclusive and collectively cover all operations.
- **Error Handling:**
  - Raises `ImpactAnalysisError` if the event's target entity ID does not exist in the Manufacturing Genome.

---

## 9. Rescheduler (Selective Rescheduling & Full Baseline)
- **Required Inputs:**
  - `current_schedule`: Active `Schedule` at `t_disruption`.
  - `impact_report`: `ImpactReport` from Impact Analyzer (`affected_operation_set`, `locked_operation_set`, `completed_ops`).
  - `constraints_context`: Updated machine availability windows (including breakdown), compatibility table, predictions.
- **Optional Inputs:**
  - `mode`: `"selective_repair"` (default) | `"full_reschedule"` (control baseline).
  - `max_scope_level`: Maximum scope-expansion attempts (default e.g. `3`).
  - `random_seed`: Explicit seed if stochastic local search is used.
- **Output Format:**
  - `RescheduleResult`:
    - `repaired_schedule`: New `Schedule` linked to `parent_schedule_id`
    - `scope_level_used` (int)
    - `recovery_compute_time_sec` (float)
    - `fallback_used` (bool)
- **Validation Requirements:**
  - **Completed and locked operations must keep identical `(machine_id, start_time_min, end_time_min)`** in `selective_repair` mode (verified by Schedule Validator).
  - If bounded repair fails Schedule Validation, invoke Impact Analyzer with `scope_level + 1` up to `max_scope_level`; if still infeasible, fall back to `full_reschedule` and set `fallback_used=True`.
- **Error Handling:**
  - Raises `RescheduleFailureError` only if even full rescheduling cannot find a feasible schedule (e.g., all compatible machines permanently down).

---

## 10. Schedule Validator (Independent Validation Gate)
- **Required Inputs:**
  - `candidate_schedule`: `Schedule` + `Schedule_Operations`.
  - `factory_constraints`: `Orders`, `Operations`, `Operation_Precedence`, `Operation_Machine_Compatibility`, `Machines`, `Materials`.
- **Optional Inputs:**
  - `disruption_events`: Active unavailability intervals (`Machine_Events`) to enforce Constraint 8.
  - `reference_schedule` + `t_disruption` + `locked_op_ids`: Required when validating a **repaired** schedule so Constraint 10 (immutability of completed/locked ops) is strictly checked.
- **Output Format:**
  - `ScheduleValidationReport`:
    - `is_feasible` (bool)
    - `violations` (list of `{constraint_id, operation_id, machine_id, detail}`)
    - `computed_metrics` (`makespan_min`, `total_tardiness_min`, `planned_cost_inr`, `planned_energy_kwh`, `utilization_pct`)
- **Validation Requirements:**
  - Deterministic: identical inputs always produce identical `is_feasible` and `violations`.
  - Checks all 12 Phase 1 constraints independently of whichever scheduler/optimizer/rescheduler generated the schedule.
- **Error Handling:**
  - Never mutates or "auto-fixes" the input schedule. Reports all detected violations transparently so the caller can reject, expand scope, or fall back.
