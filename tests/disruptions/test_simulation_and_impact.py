"""Simulation, policy comparison, impact tracking, & integration tests for Phase 13."""

from dataclasses import replace
from pathlib import Path

import pytest

from src.disruptions.disruption_config import DisruptionConfig
from src.disruptions.disruption_engine import simulate_normal_vs_disrupted
from src.disruptions.disruption_event import DisruptionEvent
from src.disruptions.disruption_report import run_phase13_experiments
from src.disruptions.machine_breakdown import create_machine_breakdown_event
from src.disruptions.material_shortage import DeferredDisruptionSupportError
from src.disruptions.processing_delay import create_processing_delay_event
from src.scheduling.schedule_builder import ScheduledOperation


def _mini_factory():
    machines = {
        "M1": {"machine_id": "M1", "hourly_cost": 600.0, "power_kw": 6.0},
        "M2": {"machine_id": "M2", "hourly_cost": 300.0, "power_kw": 3.0},
    }
    orders = {
        "O1": {"order_id": "O1", "release_time": 0.0, "due_time": 60.0},
        "O2": {"order_id": "O2", "release_time": 0.0, "due_time": 50.0},
    }
    operations = {
        "O1-01": {"operation_id": "O1-01", "order_id": "O1"},
        "O1-02": {"operation_id": "O1-02", "order_id": "O1"},
        "O2-01": {"operation_id": "O2-01", "order_id": "O2"},
    }
    edges = [("O1-01", "O1-02")]
    compat = {"O1-01": {"M1"}, "O1-02": {"M1"}, "O2-01": {"M2"}}
    # Baseline schedule: M1 runs O1-01 [0..30], then O1-02 [30..50]; M2 runs independent O2-01 [0..20] -> MS=50
    sched = [
        ScheduledOperation("S1", "SC001", "O1-01", "O1", "M1", 0.0, 30.0, 30.0, 2.0, "MANUAL", "PLANNED", "test", False),
        ScheduledOperation("S1", "SC001", "O1-02", "O1", "M1", 30.0, 50.0, 20.0, 2.0, "MANUAL", "PLANNED", "test", False),
        ScheduledOperation("S1", "SC001", "O2-01", "O2", "M2", 0.0, 20.0, 20.0, 2.0, "MANUAL", "PLANNED", "test", False),
    ]
    return machines, orders, operations, edges, compat, sched


def test_breakdown_policies_on_running_op_with_exact_hand_calculations() -> None:
    machines, orders, ops, edges, compat, sched = _mini_factory()
    # Breakdown on M1 at t=10.0 for 20.0 min (recovers at t=30.0) while O1-01 [0..30] is running!
    ev = create_machine_breakdown_event("E1", "SC001", "M1", 10.0, 20.0)

    # 1. PREEMPTIVE_RESUME: O1-01 stops at 10 (worked=10, rem=20), resumes at 30 -> finishes 50, O1-02 [50..70] -> MS=70
    res_pre = simulate_normal_vs_disrupted(
        "P", "S1", "SC001", "MANUAL", sched, machines, orders, ops, edges, compat, [ev],
        DisruptionConfig(interruption_policy="PREEMPTIVE_RESUME", recovery_prep_ratio=0.1),
    )
    assert res_pre["impact_metrics"]["original_makespan"] == 50.0
    assert res_pre["impact_metrics"]["disrupted_makespan"] == 70.0
    assert res_pre["impact_metrics"]["cost_increase_inr"] == 0.0

    # 2. RESTART: O1-01 wastes 10 min, restarts at 30 with full 30 -> finishes 60, O1-02 [60..80] -> MS=80 & +10 min busy rework!
    res_rst = simulate_normal_vs_disrupted(
        "R", "S1", "SC001", "MANUAL", sched, machines, orders, ops, edges, compat, [ev],
        DisruptionConfig(interruption_policy="RESTART", recovery_prep_ratio=0.1),
    )
    assert res_rst["impact_metrics"]["disrupted_makespan"] == 80.0
    assert res_rst["impact_metrics"]["wasted_rework_busy_time"] == 10.0
    assert res_rst["impact_metrics"]["cost_increase_inr"] == 100.0  # 600 INR/hr * (10/60)

    # 3. NON_PREEMPTIVE: O1-01 finishes at 30 untouched, breakdown deferred [30..50], O1-02 [50..70] -> MS=70, preemption_count=0!
    res_non = simulate_normal_vs_disrupted(
        "N", "S1", "SC001", "MANUAL", sched, machines, orders, ops, edges, compat, [ev],
        DisruptionConfig(interruption_policy="NON_PREEMPTIVE", recovery_prep_ratio=0.1),
    )
    assert res_non["impact_metrics"]["disrupted_makespan"] == 70.0
    non_ops = {r["operation_id"]: r for r in res_non["affected_operations"]}
    assert non_ops["O1-01"]["impact_type"] == "UNAFFECTED"
    assert non_ops["O1-02"]["impact_type"] == "DIRECTLY_AFFECTED"
    assert non_ops["O2-01"]["impact_type"] == "UNAFFECTED"


def test_processing_delay_indirect_propagation_and_same_timestamp_idle_breakdown() -> None:
    machines, orders, ops, edges, compat, sched = _mini_factory()
    # Delay O1-01 (+15 min) while O2-01 on M2 stays independent!
    delay_ev = create_processing_delay_event("E_DEL", "SC001", "O1-01", start_time=5.0, delay_duration=15.0)
    # Simultaneous breakdown right when O2-01 ends at 20.0 (complete priority=2 beats breakdown priority=6) + overlapping outage
    ov_a = create_machine_breakdown_event("E_B1", "SC001", "M2", 20.0, 10.0)
    ov_b = create_machine_breakdown_event("E_B2", "SC001", "M2", 25.0, 10.0)

    res = simulate_normal_vs_disrupted(
        "D", "S1", "SC001", "MANUAL", sched, machines, orders, ops, edges, compat,
        [delay_ev, ov_a, ov_b], DisruptionConfig(interruption_policy="PREEMPTIVE_RESUME"),
    )
    by_op = {r["operation_id"]: r for r in res["affected_operations"]}
    assert by_op["O1-01"]["impact_type"] == "DIRECTLY_AFFECTED"
    assert by_op["O1-02"]["impact_type"] == "INDIRECTLY_AFFECTED"
    assert "PREDECESSOR_DELAY" in by_op["O1-02"]["impact_source"]
    # O2-01 finished cleanly at t=20.0 BEFORE breakdown at 20.0!
    assert by_op["O2-01"]["impact_type"] == "UNAFFECTED"
    assert res["impact_metrics"]["disrupted_makespan"] == 65.0

    # Deferred event types raise cleanly instead of silent faking
    bad_ev = DisruptionEvent("E_MAT", "SC001", "MATERIAL_SHORTAGE", 10.0, 20.0)
    with pytest.raises(DeferredDisruptionSupportError):
        simulate_normal_vs_disrupted(
            "X", "S1", "SC001", "MANUAL", sched, machines, orders, ops, edges, compat,
            [bad_ev], DisruptionConfig(),
        )


def test_phase13_end_to_end_experiments_and_reproducibility(tmp_path: Path) -> None:
    cfg = DisruptionConfig(
        dataset_version="v1",
        processed_output_dir=tmp_path / "proc",
        report_output_dir=tmp_path / "rep",
    )
    out_a = run_phase13_experiments(cfg)
    out_b = run_phase13_experiments(replace(cfg, processed_output_dir=tmp_path / "proc2", report_output_dir=tmp_path / "rep2"))

    assert out_a["impact_metrics"] == out_b["impact_metrics"]
    assert all(v["valid"] for v in out_a["validation_summary"])
    for key, p in out_a["exported_csvs"].items():
        assert Path(p).exists(), f"Missing {key}"
    for md in ("disruption_summary.md", "disruption_impact_report.md", "scenario_comparison.md", "validation_report.md"):
        assert (cfg.report_output_dir / md).exists()
