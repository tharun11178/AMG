"""Unit tests for Phase 14 Graph-Guided Selective Rescheduling core modules."""

from dataclasses import replace
import pytest

from src.disruptions.disruption_generator import build_manual_disruptions
from src.rescheduling.affected_operation_selector import classify_operations_at_reschedule_time
from src.rescheduling.dependency_traversal import (
    get_compatible_machines_from_graph,
    get_downstream_operations,
    get_order_operations_from_graph,
    get_upstream_operations,
)
from src.rescheduling.frozen_operation_manager import FrozenOperationManager
from src.rescheduling.graph_impact_analyzer import analyze_graph_disruption_impact
from src.rescheduling.repair_set_builder import build_selective_repair_set
from src.rescheduling.rescheduling_config import (
    OP_STATUS_AFFECTED_UNFINISHED,
    OP_STATUS_COMPLETED,
    OP_STATUS_IN_PROGRESS_UNAFFECTED,
    OP_STATUS_INTERRUPTED_ACTIVE,
    OP_STATUS_UNAFFECTED_UNFINISHED,
    ReschedulingConfig,
)
from src.rescheduling.rescheduling_engine import (
    load_baseline_schedule,
    load_rescheduling_context,
)
from src.rescheduling.schedule_change_analyzer import analyze_schedule_changes
from src.rescheduling.schedule_stability import compute_schedule_stability
from src.scheduling.schedule_builder import ScheduledOperation


@pytest.fixture(scope="module")
def shared_phase14_env():
    cfg = ReschedulingConfig(
        experiment_id="TEST_P14_UNIT",
        population_size=12,
        generations=8,
        random_seed=42,
    )
    ctx = load_rescheduling_context(cfg)
    sched_id, algo, baseline_ops = load_baseline_schedule(cfg)
    return cfg, ctx, sched_id, algo, baseline_ops


def test_genome_dependency_traversal_and_compatibility(shared_phase14_env):
    _, ctx, _, _, _ = shared_phase14_env
    graph = ctx["graph"]

    downstream = get_downstream_operations(graph, "O005-01", include_self=False)
    assert downstream == {
        "O005-02": 1,
        "O005-03": 2,
        "O005-04": 3,
        "O005-05": 4,
        "O005-06": 5,
    }
    upstream = get_upstream_operations(graph, "O005-03", include_self=False)
    assert upstream == {"O005-02": 1, "O005-01": 2}

    route = get_order_operations_from_graph(graph, "O005")
    assert route == ["O005-01", "O005-02", "O005-03", "O005-04", "O005-05", "O005-06"]

    compat = get_compatible_machines_from_graph(graph, "O005-01")
    machines = [c["machine_id"] for c in compat]
    assert set(machines) == {"M01", "M02"}


def test_graph_impact_and_classification_policies(shared_phase14_env):
    cfg, ctx, _, _, baseline_ops = shared_phase14_env
    events = build_manual_disruptions(
        [
            {
                "event_id": "E101",
                "event_type": "MACHINE_BREAKDOWN",
                "machine_id": "M01",
                "start_time": 125.0,
                "duration": 45.0,
                "severity": "HIGH",
            }
        ],
        valid_machines=set(ctx["machines"]),
        valid_operations=set(ctx["operations"]),
    )

    impact_preempt = analyze_graph_disruption_impact(
        graph=ctx["graph"],
        baseline_ops=baseline_ops,
        events=events,
        rescheduling_time=125.0,
        interruption_policy="PREEMPTIVE_RESUME",
    )
    assert "O005-01" in impact_preempt.directly_affected_ops
    assert "O005-02" in impact_preempt.directly_affected_ops or "O005-02" in impact_preempt.precedence_dependent_ops
    assert "O005-06" in impact_preempt.precedence_dependent_ops
    assert "O001-04" in impact_preempt.unaffected_ops

    cls_preempt = classify_operations_at_reschedule_time(baseline_ops, impact_preempt)
    assert cls_preempt.by_operation["O001-01"].status == OP_STATUS_COMPLETED
    assert cls_preempt.by_operation["O001-04"].status == OP_STATUS_IN_PROGRESS_UNAFFECTED
    assert cls_preempt.by_operation["O005-01"].status == OP_STATUS_INTERRUPTED_ACTIVE
    assert cls_preempt.by_operation["O005-01"].elapsed_work == pytest.approx(5.0, abs=1e-3)
    assert cls_preempt.by_operation["O002-01"].status == OP_STATUS_UNAFFECTED_UNFINISHED

    # Under RESTART policy, elapsed_work resets to 0.0
    impact_restart = analyze_graph_disruption_impact(
        graph=ctx["graph"],
        baseline_ops=baseline_ops,
        events=events,
        rescheduling_time=125.0,
        interruption_policy="RESTART",
    )
    cls_restart = classify_operations_at_reschedule_time(baseline_ops, impact_restart)
    assert cls_restart.by_operation["O005-01"].status == OP_STATUS_INTERRUPTED_ACTIVE
    assert cls_restart.by_operation["O005-01"].elapsed_work == 0.0
    assert cls_restart.by_operation["O005-01"].remaining_work_if_same_machine == pytest.approx(19.31, abs=1e-2)

    # Under NON_PREEMPTIVE policy, already-started O005-01 completes undisturbed
    impact_np = analyze_graph_disruption_impact(
        graph=ctx["graph"],
        baseline_ops=baseline_ops,
        events=events,
        rescheduling_time=125.0,
        interruption_policy="NON_PREEMPTIVE",
    )
    cls_np = classify_operations_at_reschedule_time(baseline_ops, impact_np)
    assert cls_np.by_operation["O005-01"].status == OP_STATUS_IN_PROGRESS_UNAFFECTED
    assert cls_np.by_operation["O005-02"].status == OP_STATUS_AFFECTED_UNFINISHED


def test_controlled_repair_set_expansion_and_freezing(shared_phase14_env):
    _, ctx, _, _, baseline_ops = shared_phase14_env
    events = build_manual_disruptions(
        [
            {
                "event_id": "E101",
                "event_type": "MACHINE_BREAKDOWN",
                "machine_id": "M01",
                "start_time": 125.0,
                "duration": 45.0,
                "severity": "HIGH",
            }
        ],
        valid_machines=set(ctx["machines"]),
        valid_operations=set(ctx["operations"]),
    )
    impact = analyze_graph_disruption_impact(ctx["graph"], baseline_ops, events, 125.0, "PREEMPTIVE_RESUME")
    cls = classify_operations_at_reschedule_time(baseline_ops, impact)
    rs = build_selective_repair_set(
        graph=ctx["graph"],
        baseline_ops=baseline_ops,
        impact_report=impact,
        classification=cls,
        ctx=ctx,
        max_expansion_rounds=5,
        allow_machine_reassignment=True,
    )
    # Initial repair set must grow via controlled expansion when M01 queue collides with frozen ops,
    # OR remain selective (< total movable ops) preserving untouched unaffected operations!
    assert len(rs.final_repair_set) >= len(rs.initial_repair_set)
    assert len(rs.manager.frozen_ops) >= 1
    assert "O001-05" in rs.manager.frozen_ops
    assert len(rs.manager.immutable_ops) == len(cls.completed_ops) + len(cls.in_progress_unaffected_ops)


def test_schedule_diff_and_stability_calculations():
    base = [
        ScheduledOperation("S1", "SC1", "OP1", "O1", "M01", 0.0, 10.0, 10.0, 1.0, "GA", "OK", "ML", False),
        ScheduledOperation("S1", "SC1", "OP2", "O1", "M02", 10.0, 25.0, 15.0, 1.0, "GA", "OK", "ML", False),
        ScheduledOperation("S1", "SC1", "OP3", "O2", "M01", 10.0, 20.0, 10.0, 1.0, "GA", "OK", "ML", False),
        ScheduledOperation("S1", "SC1", "OP4", "O2", "M03", 20.0, 30.0, 10.0, 1.0, "GA", "OK", "ML", False),
    ]
    rep = [
        ScheduledOperation("S2", "SC1", "OP1", "O1", "M01", 0.0, 10.0, 10.0, 1.0, "SEL", "OK", "ML", False),
        ScheduledOperation("S2", "SC1", "OP2", "O1", "M03", 12.0, 27.0, 15.0, 1.0, "SEL", "OK", "ML", False),
        ScheduledOperation("S2", "SC1", "OP3", "O2", "M01", 10.0, 20.0, 10.0, 1.0, "SEL", "OK", "ML", False),
        ScheduledOperation("S2", "SC1", "OP4", "O2", "M03", 27.0, 37.0, 10.0, 1.0, "SEL", "OK", "ML", False),
    ]
    diff = analyze_schedule_changes("SELECTIVE", base, rep)
    assert diff.changed_operations_count == 2
    assert diff.machine_reassignments_count == 1
    assert diff.changed_operation_ids == ["OP2", "OP4"]

    stab = compute_schedule_stability(diff, movable_operations_count=2)
    assert stab.operation_change_rate == pytest.approx(0.5, abs=1e-6)
    assert stab.schedule_stability_index == pytest.approx(0.5, abs=1e-6)
    assert stab.total_abs_start_shift == pytest.approx(9.0, abs=1e-4)
