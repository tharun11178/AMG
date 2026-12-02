"""Deterministic schedule repair decoder & independent Phase 14 feasibility verifier."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from src.rescheduling.affected_operation_selector import OperationClassificationResult
from src.rescheduling.machine_reassignment import (
    compute_effective_duration,
    find_earliest_slot,
    rank_candidate_machines,
)
from src.scheduling.metrics import ScheduleMetrics, compute_schedule_metrics
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.schedule_builder import BuiltSchedule, ScheduledOperation
from src.scheduling.schedule_validator import ScheduleValidationReport, validate_schedule

_EPS = 1e-4


@dataclass
class ReschedulingValidationReport:
    """Strict independent validation covering Phase 7 constraints + disruption/frozen invariants."""

    is_feasible: bool
    phase7_report: ScheduleValidationReport
    outage_violations: List[str]
    immutable_violations: List[str]
    frozen_violations: List[str]
    decision_time_violations: List[str]
    errors: List[str]


def _topological_sort_subset(
    subset_ops: Sequence[str],
    preferred_order: Sequence[str],
    precedence_manager: PrecedenceManager,
) -> List[str]:
    """Repair a sequence of repair-set operations to strictly honor internal DAG precedence."""
    subset_set = set(subset_ops)
    rank = {op_id: idx for idx, op_id in enumerate(preferred_order)}
    indeg: Dict[str, int] = {op_id: 0 for op_id in subset_set}
    adj: Dict[str, List[str]] = {op_id: [] for op_id in subset_set}

    for op_id in subset_set:
        for pred in precedence_manager.get_predecessors(op_id):
            if pred in subset_set:
                indeg[op_id] += 1
                adj[pred].append(op_id)

    ready = sorted([op_id for op_id, deg in indeg.items() if deg == 0], key=lambda o: (rank.get(o, 10**6), o))
    result: List[str] = []
    while ready:
        curr = ready.pop(0)
        result.append(curr)
        for nxt in adj[curr]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                ready.append(nxt)
                ready.sort(key=lambda o: (rank.get(o, 10**6), o))

    if len(result) != len(subset_set):
        missing = sorted(subset_set - set(result))
        raise ValueError(f"Cycle detected in repair subset precedence DAG involving {missing}.")
    return result


def decode_repaired_schedule(
    schedule_id: str,
    scenario_id: str,
    algorithm_name: str,
    repair_sequence: Sequence[str],
    machine_overrides: Optional[Dict[str, str]],
    fixed_ops: Dict[str, ScheduledOperation],
    classification: OperationClassificationResult,
    machine_outages: Dict[str, List[Tuple[float, float, str]]],
    ctx: Dict[str, Any],
    allow_machine_reassignment: bool = True,
    preemption_resume_markers: Optional[Dict[str, Tuple[str, float, float]]] = None,
) -> Tuple[BuiltSchedule, Dict[str, str]]:
    """Deterministically decode a repair subset + fixed ops into a feasible BuiltSchedule."""
    orders = ctx["orders"]
    operations = ctx["operations"]
    precedence_manager: PrecedenceManager = ctx["precedence_manager"]
    compat_with_scores = ctx["compat_with_scores"]
    compat_sets = ctx["compat_machine_sets"]
    estimator = ctx["estimator"]
    t_resched = float(classification.rescheduling_time)
    policy = classification.interruption_policy

    # Initialize machine busy intervals from outages + fixed operations
    machine_busy: Dict[str, List[Tuple[float, float]]] = {m_id: [] for m_id in ctx["machines"]}
    for m_id, outages in machine_outages.items():
        for w_s, w_e, _ in outages:
            machine_busy.setdefault(m_id, []).append((float(w_s), float(w_e)))

    placed_ops: Dict[str, ScheduledOperation] = {}
    reassignment_reasons: Dict[str, str] = {}

    for op_id, f_op in fixed_ops.items():
        placed_ops[op_id] = ScheduledOperation(
            schedule_id=schedule_id,
            scenario_id=scenario_id,
            operation_id=f_op.operation_id,
            order_id=f_op.order_id,
            machine_id=f_op.machine_id,
            start_time=round(float(f_op.start_time), 4),
            end_time=round(float(f_op.end_time), 4),
            processing_time=round(float(f_op.end_time) - float(f_op.start_time), 4),
            setup_time=round(float(f_op.setup_time), 4),
            scheduling_algorithm=algorithm_name,
            assignment_status="FIXED",
            estimation_source=f_op.estimation_source,
            fallback_used=f_op.fallback_used,
        )
        machine_busy.setdefault(f_op.machine_id, []).append((float(f_op.start_time), float(f_op.end_time)))

    ordered_repair = _topological_sort_subset(
        subset_ops=list(repair_sequence),
        preferred_order=list(repair_sequence),
        precedence_manager=precedence_manager,
    )

    for op_id in ordered_repair:
        c_op = classification.by_operation[op_id]
        op_meta = operations[op_id]
        order_id = str(op_meta["order_id"])
        release_t = float(orders[order_id]["release_time"])

        # Precedence ready time across all predecessors (either already placed or wait: must be placed by topo/fixed!)
        pred_end = 0.0
        for pred_id in precedence_manager.get_predecessors(op_id):
            if pred_id in placed_ops:
                pred_end = max(pred_end, float(placed_ops[pred_id].end_time))

        earliest_ready = max(t_resched, release_t, pred_end)
        compat_list = compat_with_scores[op_id]
        chosen_override = machine_overrides.get(op_id) if machine_overrides else None
        if chosen_override is not None and chosen_override not in compat_sets[op_id]:
            chosen_override = None
        if chosen_override is not None and not allow_machine_reassignment and chosen_override != c_op.planned_machine_id:
            chosen_override = c_op.planned_machine_id

        if chosen_override is not None:
            m_id = chosen_override
            dur, est_src = compute_effective_duration(
                op_id=op_id,
                candidate_machine=m_id,
                planned_machine=c_op.planned_machine_id,
                op_status=c_op.status,
                remaining_if_same_machine=c_op.remaining_work_if_same_machine,
                extra_delay=c_op.extra_delay,
                estimator=estimator,
                baseline_duration=c_op.planned_duration,
            )
            start_t = find_earliest_slot(machine_busy.get(m_id, []), earliest_ready, dur)
            end_t = round(start_t + dur, 4)
            reason = (
                "ALTERNATE_MACHINE_SELECTED_BY_OPTIMIZER"
                if m_id != c_op.planned_machine_id
                else "ORIGINAL_MACHINE_SELECTED"
            )
        else:
            ranked = rank_candidate_machines(
                op_id=op_id,
                planned_machine=c_op.planned_machine_id,
                op_status=c_op.status,
                remaining_if_same_machine=c_op.remaining_work_if_same_machine,
                extra_delay=c_op.extra_delay,
                baseline_duration=c_op.planned_duration,
                earliest_ready=earliest_ready,
                compat_scores=compat_list,
                machine_busy_map=machine_busy,
                machine_outages=machine_outages,
                estimator=estimator,
                allow_machine_reassignment=allow_machine_reassignment,
            )
            best = ranked[0]
            m_id = best.machine_id
            dur = best.processing_time
            start_t = best.feasible_start
            end_t = best.feasible_end
            est_src = best.estimation_source
            reason = best.reassignment_reason

        # Record true work & preemption span cleanly
        reassignment_reasons[op_id] = reason
        if (
            c_op.status == "INTERRUPTED_ACTIVE"
            and policy == "PREEMPTIVE_RESUME"
            and m_id == c_op.planned_machine_id
            and c_op.elapsed_work > 0.0
        ):
            # Track pre-breakdown segment + post-recovery resume cleanly while keeping start_time = resume_start
            # Wait: keeping start_time = start_t (>= t_resched, >= recovery) keeps ScheduledOperation 100% outside outages,
            # while preemption_resume_markers preserves historical start for reporting!
            if preemption_resume_markers is not None:
                preemption_resume_markers[op_id] = (m_id, c_op.planned_start, round(start_t, 4))

        machine_busy.setdefault(m_id, []).append((start_t, end_t))
        placed_ops[op_id] = ScheduledOperation(
            schedule_id=schedule_id,
            scenario_id=scenario_id,
            operation_id=op_id,
            order_id=order_id,
            machine_id=m_id,
            start_time=round(start_t, 4),
            end_time=round(end_t, 4),
            processing_time=round(dur, 4),
            setup_time=round(float(op_meta["setup_time"]), 4),
            scheduling_algorithm=algorithm_name,
            assignment_status="REPAIRED" if m_id == c_op.planned_machine_id else "REASSIGNED",
            estimation_source=est_src,
            fallback_used=False,
        )

    sorted_sched = sorted(placed_ops.values(), key=lambda x: (x.start_time, x.machine_id, x.operation_id))
    built = BuiltSchedule(
        schedule_id=schedule_id,
        scenario_id=scenario_id,
        algorithm=algorithm_name,
        machine_strategy="graph_guided_repair",
        schedule_version="14.0",
        operations=sorted_sched,
        runtime_seconds=0.0,
        fallback_count=sum(1 for s in sorted_sched if s.fallback_used),
    )
    return built, reassignment_reasons


def validate_rescheduled_solution(
    built: BuiltSchedule,
    ctx: Dict[str, Any],
    machine_outages: Dict[str, List[Tuple[float, float, str]]],
    immutable_ops: Dict[str, ScheduledOperation],
    frozen_ops: Optional[Dict[str, ScheduledOperation]],
    rescheduling_time: float,
    interruption_policy: str,
) -> Tuple[ReschedulingValidationReport, ScheduleMetrics]:
    """Verify full schedule feasibility including Phase 7 rules, outage avoidance, & frozen invariance."""
    phase7_rep = validate_schedule(
        schedule_id=built.schedule_id,
        algorithm=built.algorithm,
        scheduled_operations=built.operations,
        machines=ctx["machines"],
        orders=ctx["orders"],
        operations=ctx["operations"],
        precedence_edges=ctx["precedence_edges"],
        compatibility_map=ctx["compat_machine_sets"],
    )
    metrics = compute_schedule_metrics(
        built=built,
        validation_report=phase7_rep,
        machines=ctx["machines"],
        orders=ctx["orders"],
    )

    by_op = {op.operation_id: op for op in built.operations}
    outage_violations: List[str] = []
    immutable_violations: List[str] = []
    frozen_violations: List[str] = []
    decision_time_violations: List[str] = []

    for op in built.operations:
        # 1. Machine outage overlap check
        for w_s, w_e, eid in machine_outages.get(op.machine_id, []):
            # Exception: NON_PREEMPTIVE op already running before outage starts
            is_non_preempt_running = (
                interruption_policy == "NON_PREEMPTIVE"
                and op.operation_id in immutable_ops
                and op.start_time < w_s - _EPS
            )
            if is_non_preempt_running:
                continue
            if min(op.end_time, w_e) - max(op.start_time, w_s) > _EPS:
                outage_violations.append(
                    f"{op.operation_id} on {op.machine_id} [{op.start_time}, {op.end_time}] overlaps outage {eid} [{w_s}, {w_e}]"
                )

        # 2. Movable/repaired operations must not be scheduled backward into the past (< t_resched)
        if op.operation_id not in immutable_ops and (frozen_ops is None or op.operation_id not in frozen_ops):
            if op.start_time + _EPS < rescheduling_time:
                decision_time_violations.append(
                    f"{op.operation_id} start {op.start_time} precedes rescheduling_time {rescheduling_time}"
                )

    # 3. Immutable completed & mid-flight running ops must remain unchanged
    for op_id, expected in immutable_ops.items():
        actual = by_op.get(op_id)
        if actual is None:
            immutable_violations.append(f"Missing immutable op {op_id}")
            continue
        if (
            actual.machine_id != expected.machine_id
            or abs(actual.start_time - expected.start_time) > _EPS
            or abs(actual.end_time - expected.end_time) > _EPS
        ):
            immutable_violations.append(
                f"Immutable op {op_id} altered: expected {expected.machine_id}[{expected.start_time},{expected.end_time}], "
                f"got {actual.machine_id}[{actual.start_time},{actual.end_time}]"
            )

    # 4. Frozen ops (when provided) must remain untouched
    if frozen_ops:
        for op_id, expected in frozen_ops.items():
            actual = by_op.get(op_id)
            if actual is None:
                frozen_violations.append(f"Missing frozen op {op_id}")
                continue
            if (
                actual.machine_id != expected.machine_id
                or abs(actual.start_time - expected.start_time) > _EPS
                or abs(actual.end_time - expected.end_time) > _EPS
            ):
                frozen_violations.append(
                    f"Frozen op {op_id} altered: expected {expected.machine_id}[{expected.start_time},{expected.end_time}], "
                    f"got {actual.machine_id}[{actual.start_time},{actual.end_time}]"
                )

    all_errors = (
        list(phase7_rep.errors)
        + outage_violations
        + immutable_violations
        + frozen_violations
        + decision_time_violations
    )
    rep = ReschedulingValidationReport(
        is_feasible=len(all_errors) == 0,
        phase7_report=phase7_rep,
        outage_violations=outage_violations,
        immutable_violations=immutable_violations,
        frozen_violations=frozen_violations,
        decision_time_violations=decision_time_violations,
        errors=all_errors,
    )
    return rep, metrics
