"""Unit tests for Phase 7 scheduling constraints, metrics, fallback estimation, and validator."""

import copy

from src.scheduling.metrics import compute_schedule_metrics
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.processing_time_estimator import ProcessingTimeEstimator
from src.scheduling.schedule_builder import ScheduledOperation, build_schedule
from src.scheduling.schedule_validator import validate_schedule


def _mini_factory():
    machines = {
        "M01": {"machine_id": "M01", "machine_name": "Mill", "machine_type": "Milling", "speed_factor": 1.0, "hourly_cost": 600.0, "power_kw": 6.0},
        "M02": {"machine_id": "M02", "machine_name": "Drill", "machine_type": "Drilling", "speed_factor": 1.0, "hourly_cost": 300.0, "power_kw": 3.0},
    }
    materials = {"MAT001": {"material_id": "MAT001", "hardness": 100.0}}
    products = {"PRD001": {"product_id": "PRD001", "material_id": "MAT001"}}
    orders = {
        "O001": {"order_id": "O001", "product_id": "PRD001", "quantity": 10, "release_time": 20.0, "due_time": 100.0, "priority": 3},
    }
    # Diamond precedence: OP1 -> (OP2, OP3) -> OP4 (tests multi-predecessor join!)
    operations = {
        "O001-01": {"operation_id": "O001-01", "order_id": "O001", "process_id": "PRC003", "sequence_number": 1, "setup_time": 5.0, "operation_complexity": 2},
        "O001-02": {"operation_id": "O001-02", "order_id": "O001", "process_id": "PRC003", "sequence_number": 2, "setup_time": 5.0, "operation_complexity": 2},
        "O001-03": {"operation_id": "O001-03", "order_id": "O001", "process_id": "PRC004", "sequence_number": 3, "setup_time": 5.0, "operation_complexity": 2},
        "O001-04": {"operation_id": "O001-04", "order_id": "O001", "process_id": "PRC004", "sequence_number": 4, "setup_time": 5.0, "operation_complexity": 2},
    }
    precedence_edges = [
        ("O001-01", "O001-02"),
        ("O001-01", "O001-03"),
        ("O001-02", "O001-04"),
        ("O001-03", "O001-04"),
    ]
    compat_scores = {
        "O001-01": [("M01", 0.95)],
        "O001-02": [("M01", 0.95)],
        "O001-03": [("M02", 0.95)],
        "O001-04": [("M02", 0.95), ("M01", 0.75)],
    }
    observations = [
        {"operation_id": "O001-01", "machine_id": "M01", "process_id": "PRC003", "material_id": "MAT001", "quantity": 10, "processing_time": 30.0},
        {"operation_id": "O001-02", "machine_id": "M01", "process_id": "PRC003", "material_id": "MAT001", "quantity": 10, "processing_time": 40.0},
        {"operation_id": "O001-03", "machine_id": "M02", "process_id": "PRC004", "material_id": "MAT001", "quantity": 10, "processing_time": 25.0},
        {"operation_id": "O001-04", "machine_id": "M02", "process_id": "PRC004", "material_id": "MAT001", "quantity": 10, "processing_time": 20.0},
        {"operation_id": "O001-04", "machine_id": "M01", "process_id": "PRC004", "material_id": "MAT001", "quantity": 10, "processing_time": 35.0},
    ]
    return machines, materials, products, orders, operations, precedence_edges, compat_scores, observations


def test_hand_designed_multi_predecessor_schedule_and_metrics() -> None:
    machines, materials, products, orders, operations, edges, compat_scores, observations = _mini_factory()
    pm = PrecedenceManager(list(operations.keys()), edges)
    est = ProcessingTimeEstimator(observations, operations, orders, products, materials, machines)

    built = build_schedule(
        schedule_id="SCH001",
        scenario_id="SC001",
        algorithm="FCFS",
        machine_strategy="earliest_completion_time",
        schedule_version=1,
        machines=machines,
        orders=orders,
        operations=operations,
        precedence_manager=pm,
        compatibility_map=compat_scores,
        estimator=est,
    )
    compat_sets = {op_id: {m for m, _ in mlist} for op_id, mlist in compat_scores.items()}
    val = validate_schedule("SCH001", "FCFS", built.operations, machines, orders, operations, edges, compat_sets)
    assert val.is_feasible is True

    by_op = {op.operation_id: op for op in built.operations}
    # Release time = 20.0 -> OP1 [20, 50]; OP2 [50, 90] on M01; OP3 [50, 75] on M02; OP4 waits for BOTH OP2 (90) & OP3 (75) -> M02 [90, 110]
    assert by_op["O001-01"].start_time == 20.0
    assert by_op["O001-01"].end_time == 50.0
    assert by_op["O001-02"].end_time == 90.0
    assert by_op["O001-03"].end_time == 75.0
    assert by_op["O001-04"].machine_id == "M02"
    assert by_op["O001-04"].start_time == 90.0
    assert by_op["O001-04"].end_time == 110.0

    metrics = compute_schedule_metrics(built, val, machines, orders)
    assert metrics.makespan == 110.0
    assert metrics.total_tardiness == 10.0  # 110 - due(100)
    assert metrics.tardy_orders == 1
    assert metrics.on_time_orders == 0
    # Busy: M01 = 30+40 = 70, M02 = 25+20 = 45 -> total 115 / (2 * 110) = 52.27%
    assert metrics.machine_utilization_pct == 52.27


def test_processing_time_estimator_fallback_and_provenance() -> None:
    machines, materials, products, orders, operations, _, _, observations = _mini_factory()
    # Remove observations for O001-04 completely so attribute match & deterministic fallback are tested
    filtered_obs = [o for o in observations if o["operation_id"] not in ("O001-03", "O001-04")]
    est = ProcessingTimeEstimator(filtered_obs, operations, orders, products, materials, machines)

    obs_exact = est.estimate("O001-01", "M01")
    assert obs_exact.estimation_source == "observed_exact_pair"
    assert obs_exact.fallback_used is False
    assert obs_exact.processing_time == 30.0

    fallback_res = est.estimate("O001-04", "M02")
    assert fallback_res.estimation_source == "deterministic_fallback"
    assert fallback_res.fallback_used is True
    assert fallback_res.processing_time > 0.0


def test_validator_detects_all_invalid_schedule_scenarios() -> None:
    machines, materials, products, orders, operations, edges, compat_scores, observations = _mini_factory()
    pm = PrecedenceManager(list(operations.keys()), edges)
    est = ProcessingTimeEstimator(observations, operations, orders, products, materials, machines)
    built = build_schedule(
        "SCH001", "SC001", "FCFS", "earliest_completion_time", 1,
        machines, orders, operations, pm, compat_scores, est,
    )
    compat_sets = {op_id: {m for m, _ in mlist} for op_id, mlist in compat_scores.items()}

    # 1. Missing operation
    rep_missing = validate_schedule("SCH001", "FCFS", built.operations[:-1], machines, orders, operations, edges, compat_sets)
    assert rep_missing.is_feasible is False
    assert any("Missing unscheduled" in e for e in rep_missing.errors)

    # 2. Duplicate operation
    dup_ops = list(built.operations) + [built.operations[0]]
    rep_dup = validate_schedule("SCH001", "FCFS", dup_ops, machines, orders, operations, edges, compat_sets)
    assert rep_dup.is_feasible is False
    assert any("Duplicate scheduled" in e for e in rep_dup.errors)

    # 3. Incompatible machine + Release violation + Precedence violation + Machine overlap
    bad_ops = copy.deepcopy(built.operations)
    op0 = bad_ops[0]
    bad_ops[0] = ScheduledOperation(
        op0.schedule_id, op0.scenario_id, op0.operation_id, op0.order_id,
        "M02",  # Incompatible machine for O001-01!
        5.0,    # < release_time 20.0!
        35.0, 30.0, op0.setup_time, op0.scheduling_algorithm, op0.assignment_status, op0.estimation_source, op0.fallback_used,
    )
    # Overlap O001-03 on M02 at [20.0, 45.0] AND start O001-02 before O001-01 ends (30.0 < 35.0)
    for idx, item in enumerate(bad_ops):
        if item.operation_id == "O001-02":
            bad_ops[idx] = ScheduledOperation(
                item.schedule_id, item.scenario_id, item.operation_id, item.order_id,
                item.machine_id, 30.0, 70.0, 40.0, item.setup_time, item.scheduling_algorithm,
                item.assignment_status, item.estimation_source, item.fallback_used,
            )
        if item.operation_id == "O001-03":
            bad_ops[idx] = ScheduledOperation(
                item.schedule_id, item.scenario_id, item.operation_id, item.order_id,
                "M02", 20.0, 45.0, 25.0, item.setup_time, item.scheduling_algorithm,
                item.assignment_status, item.estimation_source, item.fallback_used,
            )

    rep_multi = validate_schedule("SCH001", "FCFS", bad_ops, machines, orders, operations, edges, compat_sets)
    assert rep_multi.is_feasible is False
    err_text = "\n".join(rep_multi.errors)
    assert "Compatibility violation" in err_text
    assert "Release time violation" in err_text
    assert "Precedence violation" in err_text
    assert "Machine overlap" in err_text
