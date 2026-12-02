"""Integration, feasibility, reproducibility, and Full vs Selective comparison tests."""

from dataclasses import replace
import pytest

from src.disruptions.disruption_generator import build_manual_disruptions, generate_random_disruptions
from src.rescheduling.rescheduling_config import ReschedulingConfig
from src.rescheduling.rescheduling_engine import (
    load_baseline_schedule,
    load_rescheduling_context,
    run_rescheduling_comparison,
)


@pytest.fixture(scope="module")
def p14_ctx():
    cfg = ReschedulingConfig(
        experiment_id="INT_P14",
        population_size=14,
        generations=12,
        random_seed=42,
    )
    ctx = load_rescheduling_context(cfg)
    sched_id, algo, ga_ops = load_baseline_schedule(cfg)
    return cfg, ctx, (sched_id, algo, ga_ops)


def test_selective_vs_full_breakdown_feasibility_and_stability(p14_ctx):
    cfg, ctx, baseline = p14_ctx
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
    res = run_rescheduling_comparison(cfg, events, ctx=ctx, baseline_schedule=baseline)

    sel_val = res["selective_result"].validation
    full_val = res["full_result"].validation
    assert sel_val.is_feasible, sel_val.errors
    assert full_val.is_feasible, full_val.errors
    assert len(sel_val.outage_violations) == 0
    assert len(sel_val.frozen_violations) == 0
    assert len(sel_val.immutable_violations) == 0

    pw = res["comparison_summary"]
    assert pw.changed_ops_selective <= pw.changed_ops_full
    assert pw.stability_selective >= pw.stability_full
    assert pw.makespan_selective <= pw.makespan_no_resched_disrupted + 1e-3


def test_reproducibility_under_fixed_seed(p14_ctx):
    cfg, ctx, baseline = p14_ctx
    events = generate_random_disruptions(
        num_disruptions=2,
        scenario_id=cfg.scenario_id,
        candidate_machines=sorted(ctx["machines"]),
        candidate_operations=sorted(ctx["operations"]),
        random_seed=77,
    )
    r1 = run_rescheduling_comparison(replace(cfg, random_seed=19), events, ctx=ctx, baseline_schedule=baseline)
    r2 = run_rescheduling_comparison(replace(cfg, random_seed=19), events, ctx=ctx, baseline_schedule=baseline)

    ops1 = [(o.operation_id, o.machine_id, o.start_time, o.end_time) for o in r1["selective_result"].schedule.operations]
    ops2 = [(o.operation_id, o.machine_id, o.start_time, o.end_time) for o in r2["selective_result"].schedule.operations]
    assert ops1 == ops2
    assert r1["comparison_summary"].makespan_full == r2["comparison_summary"].makespan_full


def test_all_interruption_policies_and_processing_delay(p14_ctx):
    cfg, ctx, baseline = p14_ctx
    mixed_events = build_manual_disruptions(
        [
            {
                "event_id": "E201",
                "event_type": "MAINTENANCE",
                "machine_id": "M03",
                "start_time": 110.0,
                "duration": 40.0,
                "maintenance_type": "UNPLANNED_PM",
                "severity": "MEDIUM",
            },
            {
                "event_id": "E202",
                "event_type": "PROCESSING_DELAY",
                "operation_id": "O001-02",
                "machine_id": "M02",
                "start_time": 24.23,
                "duration": 22.0,
                "severity": "MEDIUM",
            },
        ],
        valid_machines=set(ctx["machines"]),
        valid_operations=set(ctx["operations"]),
    )
    for policy in ("PREEMPTIVE_RESUME", "NON_PREEMPTIVE", "RESTART"):
        c_p = replace(cfg, experiment_id=f"INT_{policy}", interruption_policy=policy, population_size=10, generations=6)
        res = run_rescheduling_comparison(c_p, mixed_events, ctx=ctx, baseline_schedule=baseline)
        assert res["selective_result"].validation.is_feasible
        assert res["full_result"].validation.is_feasible
        assert len(res["explanations"]) == len(baseline[2])
