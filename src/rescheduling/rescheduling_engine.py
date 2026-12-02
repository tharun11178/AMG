"""Top-level Phase 14 comparison engine orchestrating No-Resched, Full, and Selective Rescheduling."""

from collections import defaultdict
from dataclasses import replace
from typing import Any, Dict, List, Sequence, Set, Tuple

import networkx as nx

from src.disruptions.disruption_config import DisruptionConfig
from src.disruptions.disruption_engine import simulate_normal_vs_disrupted
from src.disruptions.disruption_event import DisruptionEvent
from src.disruptions.disruption_scheduler import load_schedule_for_disruption
from src.manufacturing_genome.graph_builder import build_graph_from_datasets
from src.manufacturing_genome.graph_export import reload_graph_from_json
from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.schedule_evaluator import load_optimization_context
from src.rescheduling.full_rescheduler import FullReschedulingResult, run_full_rescheduling
from src.rescheduling.rescheduling_config import ReschedulingConfig
from src.rescheduling.rescheduling_explainer import build_rescheduling_explanations
from src.rescheduling.rescheduling_metrics import (
    MethodReschedulingMetrics,
    ReschedulingComparisonSummary,
    build_pairwise_comparison,
)
from src.rescheduling.schedule_change_analyzer import (
    ScheduleDiffSummary,
    analyze_schedule_changes,
)
from src.rescheduling.schedule_repair import validate_rescheduled_solution
from src.rescheduling.schedule_stability import (
    ScheduleStabilityMetrics,
    compute_schedule_stability,
)
from src.rescheduling.selective_rescheduler import (
    SelectiveReschedulingResult,
    run_selective_rescheduling,
)
from src.scheduling.metrics import compute_schedule_metrics
from src.scheduling.schedule_builder import BuiltSchedule, ScheduledOperation
from src.scheduling.schedule_validator import validate_schedule


def load_rescheduling_context(config: ReschedulingConfig) -> Dict[str, Any]:
    """Load factory datasets, Phase 6 Manufacturing Genome graph, and Phase 10 ML estimator."""
    ga_proxy = GAConfig(
        dataset_version=config.dataset_version,
        scenario_id=config.scenario_id,
        processing_time_source=config.processing_time_source,
        selected_ml_dir=config.selected_ml_dir,
        graph_json_path=config.graph_json_path,
        schema_dir=config.schema_dir,
        processed_dir=config.processed_dir,
        shift=config.shift,
        default_workload=config.default_workload,
    )
    ctx = load_optimization_context(ga_proxy)
    datasets = load_cleaned_datasets(
        processed_dir=config.resolved_processed_dir,
        schema_dir=config.schema_dir,
    )
    graph: nx.DiGraph = (
        reload_graph_from_json(config.graph_json_path)
        if config.graph_json_path.exists()
        else build_graph_from_datasets(datasets)
    )
    ctx["datasets"] = datasets
    ctx["graph"] = graph
    return ctx


def load_baseline_schedule(
    config: ReschedulingConfig,
) -> tuple[str, str, List[ScheduledOperation]]:
    """Load target pre-disruption schedule via Phase 13 loader without duplication."""
    d_cfg = DisruptionConfig(
        dataset_version=config.dataset_version,
        scenario_id=config.scenario_id,
        experiment_id=config.experiment_id,
        schedule_source=config.schedule_source,
        interruption_policy=config.interruption_policy,
        random_seed=config.random_seed,
        schema_dir=config.schema_dir,
        processed_dir=config.resolved_processed_dir,
        graph_json_path=config.graph_json_path,
        phase11_best_schedule_json=config.phase11_best_schedule_json,
        phase12_pareto_json=config.phase12_pareto_json,
        phase12_solution_id=config.phase12_solution_id,
    )
    return load_schedule_for_disruption(d_cfg)


def _group_events_into_waves(events: Sequence[DisruptionEvent]) -> List[Tuple[float, List[DisruptionEvent]]]:
    """Group disruptions by trigger timestamp while carrying any still-active ongoing outages."""
    if not events:
        return [(0.0, [])]
    trigger_times = sorted({round(float(e.event_start_time), 4) for e in events})
    waves: List[Tuple[float, List[DisruptionEvent]]] = []
    for t in trigger_times:
        active_or_new: List[DisruptionEvent] = []
        for ev in events:
            s_t = float(ev.event_start_time)
            e_t = float(ev.recovery_time if ev.recovery_time is not None else s_t + ev.event_duration)
            # Include events triggering now OR active machine outages still ongoing past t (avoid re-applying past delays)
            if abs(s_t - t) <= 1e-4 or (
                ev.event_type != "PROCESSING_DELAY" and s_t <= t + 1e-4 and e_t > t + 1e-4
            ):
                active_or_new.append(ev)
        waves.append((t, active_or_new))
    return waves


def _to_method_metrics(
    experiment_id: str,
    scenario_id: str,
    method_name: str,
    schedule_id: str,
    policy: str,
    t_resched: float,
    is_feasible: bool,
    mk_orig: float,
    mk_no_resched: float,
    td_orig: float,
    td_no_resched: float,
    sched_metrics: Any,
    stability: ScheduleStabilityMetrics,
    completed_cnt: int,
    in_prog_unaff_cnt: int,
    affected_cnt: int,
    frozen_cnt: int,
    expanded_cnt: int,
    runtime_s: float,
    evals: int,
) -> MethodReschedulingMetrics:
    mk_rec = round(float(sched_metrics.makespan), 4)
    td_rec = round(float(sched_metrics.total_tardiness), 4)
    return MethodReschedulingMetrics(
        experiment_id=experiment_id,
        scenario_id=scenario_id,
        method_name=method_name,
        schedule_id=schedule_id,
        interruption_policy=policy,
        rescheduling_time=round(float(t_resched), 4),
        is_feasible=is_feasible,
        makespan_baseline=round(float(mk_orig), 4),
        makespan_no_resched_disrupted=round(float(mk_no_resched), 4),
        makespan_recovered=mk_rec,
        makespan_recovery_gain_vs_no_resched=round(float(mk_no_resched) - mk_rec, 4),
        makespan_delay_vs_original=round(mk_rec - float(mk_orig), 4),
        total_tardiness_baseline=round(float(td_orig), 4),
        total_tardiness_no_resched_disrupted=round(float(td_no_resched), 4),
        total_tardiness_recovered=td_rec,
        tardy_orders_count=int(sched_metrics.tardy_orders),
        total_cost=round(float(sched_metrics.total_cost), 4),
        total_energy=round(float(sched_metrics.total_energy), 4),
        machine_utilization=round(float(sched_metrics.machine_utilization_pct), 4),
        total_operations=stability.total_operations,
        completed_ops_count=completed_cnt,
        in_progress_unaffected_ops_count=in_prog_unaff_cnt,
        affected_ops_count=affected_cnt,
        frozen_ops_count=frozen_cnt,
        expanded_unfrozen_ops_count=expanded_cnt,
        movable_ops_count=stability.movable_operations_count,
        changed_operations_count=stability.changed_operations_count,
        machine_reassignments_count=stability.machine_reassignments_count,
        operation_change_rate=stability.operation_change_rate,
        movable_change_rate=stability.movable_change_rate,
        schedule_stability_index=stability.schedule_stability_index,
        mean_abs_start_shift=stability.mean_abs_start_shift,
        rms_start_shift=stability.rms_start_shift,
        runtime_seconds=round(float(runtime_s), 4),
        candidate_evaluations=evals,
    )


def run_rescheduling_comparison(
    config: ReschedulingConfig,
    events: Sequence[DisruptionEvent],
    ctx: Dict[str, Any] | None = None,
    baseline_schedule: tuple[str, str, List[ScheduledOperation]] | None = None,
) -> Dict[str, Any]:
    """Run Phase 13 No-Resched, Rolling Full Rescheduling, and Rolling Selective Rescheduling."""
    local_ctx = ctx if ctx is not None else load_rescheduling_context(config)
    sched_id, sched_algo, baseline_ops = (
        baseline_schedule if baseline_schedule is not None else load_baseline_schedule(config)
    )
    graph: nx.DiGraph = local_ctx["graph"]

    base_built = BuiltSchedule(
        schedule_id=sched_id,
        scenario_id=config.scenario_id,
        algorithm=sched_algo,
        machine_strategy="baseline",
        schedule_version="baseline",
        operations=list(baseline_ops),
        runtime_seconds=0.0,
        fallback_count=0,
    )
    base_val = validate_schedule(
        schedule_id=sched_id,
        algorithm=sched_algo,
        scheduled_operations=baseline_ops,
        machines=local_ctx["machines"],
        orders=local_ctx["orders"],
        operations=local_ctx["operations"],
        precedence_edges=local_ctx["precedence_edges"],
        compatibility_map=local_ctx["compat_machine_sets"],
    )
    base_metrics = compute_schedule_metrics(base_built, base_val, local_ctx["machines"], local_ctx["orders"])

    # Phase 13 No-Rescheduling Disrupted Simulation
    d_cfg = DisruptionConfig(
        dataset_version=config.dataset_version,
        scenario_id=config.scenario_id,
        experiment_id=config.experiment_id,
        schedule_source=config.schedule_source,
        interruption_policy=config.interruption_policy,
        random_seed=config.random_seed,
        schema_dir=config.schema_dir,
        processed_dir=config.resolved_processed_dir,
        graph_json_path=config.graph_json_path,
        phase11_best_schedule_json=config.phase11_best_schedule_json,
        phase12_pareto_json=config.phase12_pareto_json,
        phase12_solution_id=config.phase12_solution_id,
    )
    p13_sim = simulate_normal_vs_disrupted(
        experiment_id=config.experiment_id,
        schedule_id=sched_id,
        scenario_id=config.scenario_id,
        algorithm=sched_algo,
        scheduled_operations=list(baseline_ops),
        machines=local_ctx["machines"],
        orders=local_ctx["orders"],
        operations=local_ctx["operations"],
        precedence_edges=local_ctx["precedence_edges"],
        compatibility_sets=local_ctx["compat_machine_sets"],
        disruptions=[replace(ev) for ev in events],
        config=d_cfg,
    )
    mk_no_resched = float(p13_sim["disrupted_result"]["metrics"].makespan)
    td_no_resched = float(p13_sim["disrupted_result"]["metrics"].total_tardiness)

    # Partition disruptions into sequential reactive trigger waves (respecting causality!)
    # If config.rescheduling_time is explicitly fixed, treat all events in a single wave at that time.
    if config.rescheduling_time is not None:
        waves = [(float(config.rescheduling_time), list(events))]
    else:
        waves = _group_events_into_waves(events)

    # Selective Rolling Reactive Waves
    curr_sel_ops = list(baseline_ops)
    sel_wave_results: List[SelectiveReschedulingResult] = []
    sel_total_runtime = 0.0
    sel_total_evals = 0
    sel_all_impacted: Set[str] = set()
    sel_all_expanded: Set[str] = set()

    for w_idx, (w_time, w_events) in enumerate(waves, start=1):
        w_cfg = replace(config, rescheduling_time=w_time, random_seed=config.random_seed + (w_idx - 1))
        sel_w = run_selective_rescheduling(
            graph=graph,
            baseline_ops=curr_sel_ops,
            events=w_events,
            ctx=local_ctx,
            config=w_cfg,
            schedule_id=f"{config.experiment_id}_SELECTIVE",
        )
        sel_wave_results.append(sel_w)
        curr_sel_ops = sel_w.schedule.operations
        sel_total_runtime += sel_w.runtime_seconds
        sel_total_evals += sel_w.optimization_outcome.candidate_evaluations
        sel_all_impacted.update(sel_w.impact_report.impacted_ops)
        sel_all_expanded.update(r.operation_id for r in sel_w.repair_set_result.manager.unfreeze_history)

    selective_res = sel_wave_results[-1]

    # Full Rolling Reactive Waves (under identical causal wave structure & estimator!)
    curr_full_ops = list(baseline_ops)
    full_wave_results: List[FullReschedulingResult] = []
    full_total_runtime = 0.0
    full_total_evals = 0
    full_all_movable: Set[str] = set()

    for w_idx, (w_time, w_events) in enumerate(waves, start=1):
        w_cfg = replace(config, rescheduling_time=w_time, random_seed=config.random_seed + (w_idx - 1))
        full_w = run_full_rescheduling(
            graph=graph,
            baseline_ops=curr_full_ops,
            events=w_events,
            ctx=local_ctx,
            config=w_cfg,
            schedule_id=f"{config.experiment_id}_FULL",
        )
        full_wave_results.append(full_w)
        curr_full_ops = full_w.schedule.operations
        full_total_runtime += full_w.runtime_seconds
        full_total_evals += full_w.optimization_outcome.candidate_evaluations
        full_all_movable.update(full_w.movable_ops)

    full_res = full_wave_results[-1]

    # End-to-end independent validation against ALL cumulative outages (safety invariant!)
    all_outages: Dict[str, List[Tuple[float, float, str]]] = {}
    for ev in events:
        if ev.event_type in ("MACHINE_BREAKDOWN", "MACHINE_DOWNTIME", "MAINTENANCE") and ev.machine_id:
            s_t = float(ev.event_start_time)
            e_t = float(ev.recovery_time if ev.recovery_time is not None else s_t + ev.event_duration)
            all_outages.setdefault(ev.machine_id, []).append((s_t, e_t, ev.event_id))

    # Validate final schedules against ALL precedence, compatibility, capacity, & cumulative outages
    first_t_resched = waves[0][0]
    cum_sel_imm: Dict[str, ScheduledOperation] = {}
    for w in sel_wave_results:
        cum_sel_imm.update(w.repair_set_result.manager.immutable_ops)
    cum_full_imm: Dict[str, ScheduledOperation] = {}
    for w in full_wave_results:
        cum_full_imm.update(w.immutable_ops)

    final_sel_val, final_sel_metrics = validate_rescheduled_solution(
        built=selective_res.schedule,
        ctx=local_ctx,
        machine_outages=all_outages,
        immutable_ops=cum_sel_imm,
        frozen_ops=None,
        rescheduling_time=first_t_resched,
        interruption_policy=config.interruption_policy,
    )
    final_full_val, final_full_metrics = validate_rescheduled_solution(
        built=full_res.schedule,
        ctx=local_ctx,
        machine_outages=all_outages,
        immutable_ops=cum_full_imm,
        frozen_ops=None,
        rescheduling_time=first_t_resched,
        interruption_policy=config.interruption_policy,
    )

    # Change & Stability analyses compared cleanly against the ORIGINAL pre-disruption baseline
    sel_diff: ScheduleDiffSummary = analyze_schedule_changes(
        "SELECTIVE_RESCHEDULE", baseline_ops, selective_res.schedule.operations
    )
    full_diff: ScheduleDiffSummary = analyze_schedule_changes(
        "FULL_RESCHEDULE", baseline_ops, full_res.schedule.operations
    )

    # Operations untouched across ALL waves stay effectively frozen relative to original schedule
    sel_repair_union = set().union(*(w.repair_set_result.final_repair_set for w in sel_wave_results))
    sel_frozen_retained_end_to_end = len(set(sel_wave_results[0].classification.unaffected_unfinished_ops) - sel_repair_union)
    sel_counts_w1 = sel_wave_results[0].repair_set_result.manager.snapshot_counts()

    sel_stab = compute_schedule_stability(sel_diff, movable_operations_count=max(1, len(sel_repair_union)))
    full_stab = compute_schedule_stability(full_diff, movable_operations_count=max(1, len(full_all_movable)))

    sel_method_m = _to_method_metrics(
        experiment_id=config.experiment_id,
        scenario_id=config.scenario_id,
        method_name="GRAPH_GUIDED_SELECTIVE",
        schedule_id=selective_res.schedule.schedule_id,
        policy=config.interruption_policy,
        t_resched=first_t_resched,
        is_feasible=final_sel_val.is_feasible,
        mk_orig=base_metrics.makespan,
        mk_no_resched=mk_no_resched,
        td_orig=base_metrics.total_tardiness,
        td_no_resched=td_no_resched,
        sched_metrics=final_sel_metrics,
        stability=sel_stab,
        completed_cnt=sel_counts_w1["completed_operations"],
        in_prog_unaff_cnt=sel_counts_w1["in_progress_unaffected_operations"],
        affected_cnt=len(sel_all_impacted),
        frozen_cnt=sel_frozen_retained_end_to_end,
        expanded_cnt=len(sel_all_expanded),
        runtime_s=round(sel_total_runtime, 4),
        evals=sel_total_evals,
    )
    full_method_m = _to_method_metrics(
        experiment_id=config.experiment_id,
        scenario_id=config.scenario_id,
        method_name="FULL_RESCHEDULE",
        schedule_id=full_res.schedule.schedule_id,
        policy=config.interruption_policy,
        t_resched=first_t_resched,
        is_feasible=final_full_val.is_feasible,
        mk_orig=base_metrics.makespan,
        mk_no_resched=mk_no_resched,
        td_orig=base_metrics.total_tardiness,
        td_no_resched=td_no_resched,
        sched_metrics=final_full_metrics,
        stability=full_stab,
        completed_cnt=len(full_wave_results[0].classification.completed_ops),
        in_prog_unaff_cnt=len(full_wave_results[0].classification.in_progress_unaffected_ops),
        affected_cnt=len(sel_all_impacted),
        frozen_cnt=0,
        expanded_cnt=0,
        runtime_s=round(full_total_runtime, 4),
        evals=full_total_evals,
    )

    pairwise: ReschedulingComparisonSummary = build_pairwise_comparison(
        experiment_id=config.experiment_id,
        scenario_id=config.scenario_id,
        interruption_policy=config.interruption_policy,
        rescheduling_time=first_t_resched,
        full_m=full_method_m,
        sel_m=sel_method_m,
    )

    explanations = build_rescheduling_explanations(
        experiment_id=config.experiment_id,
        scenario_id=config.scenario_id,
        selective_result=sel_wave_results[0],
        selective_diff=sel_diff,
    )

    # Update final validation objects on returned Wave-last snapshots so tests check cumulative feasibility cleanly
    selective_res.validation = final_sel_val
    selective_res.metrics = final_sel_metrics
    full_res.validation = final_full_val
    full_res.metrics = final_full_metrics

    return {
        "config": config,
        "baseline_schedule_id": sched_id,
        "baseline_ops": baseline_ops,
        "baseline_metrics": base_metrics,
        "phase13_no_resched": p13_sim,
        "selective_result": selective_res,
        "selective_waves": sel_wave_results,
        "full_result": full_res,
        "full_waves": full_wave_results,
        "selective_diff": sel_diff,
        "full_diff": full_diff,
        "selective_stability": sel_stab,
        "full_stability": full_stab,
        "selective_metrics": sel_method_m,
        "full_metrics": full_method_m,
        "comparison_summary": pairwise,
        "explanations": explanations,
    }
