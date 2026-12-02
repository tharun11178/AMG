"""Unified Phase 14 comparison metrics unifying recovery KPIs, stability, and runtime."""

from dataclasses import asdict, dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class MethodReschedulingMetrics:
    """Single-method recovery, feasibility, stability, and computational performance metrics."""

    experiment_id: str
    scenario_id: str
    method_name: str
    schedule_id: str
    interruption_policy: str
    rescheduling_time: float
    is_feasible: bool
    makespan_baseline: float
    makespan_no_resched_disrupted: float
    makespan_recovered: float
    makespan_recovery_gain_vs_no_resched: float
    makespan_delay_vs_original: float
    total_tardiness_baseline: float
    total_tardiness_no_resched_disrupted: float
    total_tardiness_recovered: float
    tardy_orders_count: int
    total_cost: float
    total_energy: float
    machine_utilization: float
    total_operations: int
    completed_ops_count: int
    in_progress_unaffected_ops_count: int
    affected_ops_count: int
    frozen_ops_count: int
    expanded_unfrozen_ops_count: int
    movable_ops_count: int
    changed_operations_count: int
    machine_reassignments_count: int
    operation_change_rate: float
    movable_change_rate: float
    schedule_stability_index: float
    mean_abs_start_shift: float
    rms_start_shift: float
    runtime_seconds: float
    candidate_evaluations: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ReschedulingComparisonSummary:
    """Controlled pairwise comparison: Full Rescheduling Baseline vs Graph-Guided Selective Rescheduling."""

    experiment_id: str
    scenario_id: str
    interruption_policy: str
    rescheduling_time: float
    full_feasible: bool
    selective_feasible: bool
    makespan_original: float
    makespan_no_resched_disrupted: float
    makespan_full: float
    makespan_selective: float
    makespan_diff_selective_minus_full: float
    makespan_pct_gap_vs_full: float
    tardiness_full: float
    tardiness_selective: float
    tardiness_diff_selective_minus_full: float
    changed_ops_full: int
    changed_ops_selective: int
    changed_ops_reduction_count: int
    changed_ops_reduction_pct: float
    reassignments_full: int
    reassignments_selective: int
    stability_full: float
    stability_selective: float
    stability_gain: float
    rms_shift_full: float
    rms_shift_selective: float
    runtime_full_s: float
    runtime_selective_s: float
    runtime_speedup_ratio: float
    frozen_ops_retained: int
    expanded_unfrozen_ops: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def build_pairwise_comparison(
    experiment_id: str,
    scenario_id: str,
    interruption_policy: str,
    rescheduling_time: float,
    full_m: MethodReschedulingMetrics,
    sel_m: MethodReschedulingMetrics,
) -> ReschedulingComparisonSummary:
    """Compute fair pairwise deltas between Full Baseline and Selective Rescheduling."""
    mk_diff = round(sel_m.makespan_recovered - full_m.makespan_recovered, 4)
    mk_pct = round(100.0 * mk_diff / max(1e-6, full_m.makespan_recovered), 4)
    td_diff = round(sel_m.total_tardiness_recovered - full_m.total_tardiness_recovered, 4)
    ch_red = full_m.changed_operations_count - sel_m.changed_operations_count
    ch_red_pct = (
        round(100.0 * ch_red / full_m.changed_operations_count, 2)
        if full_m.changed_operations_count > 0
        else 0.0
    )
    stab_gain = round(sel_m.schedule_stability_index - full_m.schedule_stability_index, 6)
    speedup = round(full_m.runtime_seconds / max(1e-4, sel_m.runtime_seconds), 3)

    return ReschedulingComparisonSummary(
        experiment_id=experiment_id,
        scenario_id=scenario_id,
        interruption_policy=interruption_policy,
        rescheduling_time=round(float(rescheduling_time), 4),
        full_feasible=full_m.is_feasible,
        selective_feasible=sel_m.is_feasible,
        makespan_original=full_m.makespan_baseline,
        makespan_no_resched_disrupted=full_m.makespan_no_resched_disrupted,
        makespan_full=full_m.makespan_recovered,
        makespan_selective=sel_m.makespan_recovered,
        makespan_diff_selective_minus_full=mk_diff,
        makespan_pct_gap_vs_full=mk_pct,
        tardiness_full=full_m.total_tardiness_recovered,
        tardiness_selective=sel_m.total_tardiness_recovered,
        tardiness_diff_selective_minus_full=td_diff,
        changed_ops_full=full_m.changed_operations_count,
        changed_ops_selective=sel_m.changed_operations_count,
        changed_ops_reduction_count=ch_red,
        changed_ops_reduction_pct=ch_red_pct,
        reassignments_full=full_m.machine_reassignments_count,
        reassignments_selective=sel_m.machine_reassignments_count,
        stability_full=full_m.schedule_stability_index,
        stability_selective=sel_m.schedule_stability_index,
        stability_gain=stab_gain,
        rms_shift_full=full_m.rms_start_shift,
        rms_shift_selective=sel_m.rms_start_shift,
        runtime_full_s=full_m.runtime_seconds,
        runtime_selective_s=sel_m.runtime_seconds,
        runtime_speedup_ratio=speedup,
        frozen_ops_retained=sel_m.frozen_ops_count,
        expanded_unfrozen_ops=sel_m.expanded_unfrozen_ops_count,
    )
