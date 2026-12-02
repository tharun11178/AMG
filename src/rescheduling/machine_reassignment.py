"""Compatibility-aware machine selection and slot evaluation using Manufacturing Genome + ML durations."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from src.optimization.schedule_evaluator import UnifiedDurationEstimator

_EPS = 1e-6


@dataclass(frozen=True)
class MachineCandidateScore:
    """Evaluation of one compatible candidate machine for placing a repairable operation."""

    machine_id: str
    feasible_start: float
    processing_time: float
    feasible_end: float
    compatibility_score: float
    reassigned_from_original: bool
    reassignment_reason: str
    estimation_source: str


def build_busy_intervals(
    fixed_ops_on_machine: Sequence[Tuple[float, float, str]],
    outages_on_machine: Sequence[Tuple[float, float, str]],
    exclude_op_id: Optional[str] = None,
) -> List[Tuple[float, float]]:
    """Combine fixed operation intervals and disruption outages into sorted non-empty busy intervals."""
    intervals: List[Tuple[float, float]] = []
    for s, e, oid in fixed_ops_on_machine:
        if exclude_op_id and oid == exclude_op_id:
            continue
        if e - s > _EPS:
            intervals.append((float(s), float(e)))
    for s, e, _ in outages_on_machine:
        if e - s > _EPS:
            intervals.append((float(s), float(e)))
    intervals.sort()
    return intervals


def find_earliest_slot(
    busy_intervals: Sequence[Tuple[float, float]],
    earliest_ready: float,
    duration: float,
) -> float:
    """Find the earliest start >= earliest_ready fitting duration without overlapping busy_intervals."""
    t = float(earliest_ready)
    dur = max(0.0, float(duration))
    for b_start, b_end in sorted(busy_intervals):
        if b_end <= t + _EPS:
            continue
        if t + dur <= b_start + _EPS:
            break
        t = max(t, b_end)
    return round(t, 4)


def compute_effective_duration(
    op_id: str,
    candidate_machine: str,
    planned_machine: str,
    op_status: str,
    remaining_if_same_machine: float,
    extra_delay: float,
    estimator: UnifiedDurationEstimator,
    baseline_duration: float,
) -> Tuple[float, str]:
    """Return effective processing duration on candidate_machine accounting for policy & preemption."""
    est = estimator.estimate(op_id, candidate_machine)
    if candidate_machine == planned_machine:
        if op_status == "INTERRUPTED_ACTIVE":
            return round(float(remaining_if_same_machine), 4), est.estimation_source
        base_dur = float(baseline_duration) if abs(baseline_duration - est.processing_time) < 1e-3 else float(est.processing_time)
        return round(base_dur + float(extra_delay), 4), est.estimation_source

    # Switching to another machine requires full setup/cut duration on that machine + any operation-inherent delay
    return round(float(est.processing_time) + float(extra_delay), 4), est.estimation_source


def rank_candidate_machines(
    op_id: str,
    planned_machine: str,
    op_status: str,
    remaining_if_same_machine: float,
    extra_delay: float,
    baseline_duration: float,
    earliest_ready: float,
    compat_scores: Sequence[Tuple[str, float]],
    machine_busy_map: Dict[str, List[Tuple[float, float]]],
    machine_outages: Dict[str, List[Tuple[float, float, str]]],
    estimator: UnifiedDurationEstimator,
    allow_machine_reassignment: bool = True,
) -> List[MachineCandidateScore]:
    """Rank all compatible machines for op_id by earliest completion, ML duration, and compatibility."""
    candidates: List[MachineCandidateScore] = []
    # Check if original planned machine is currently in outage overlapping earliest_ready
    orig_outage_blocking = any(
        earliest_ready >= w_s - _EPS and earliest_ready < w_e - _EPS
        for w_s, w_e, _ in machine_outages.get(planned_machine, [])
    )

    for m_id, compat_score in compat_scores:
        if not allow_machine_reassignment and m_id != planned_machine:
            continue

        dur, est_src = compute_effective_duration(
            op_id=op_id,
            candidate_machine=m_id,
            planned_machine=planned_machine,
            op_status=op_status,
            remaining_if_same_machine=remaining_if_same_machine,
            extra_delay=extra_delay,
            estimator=estimator,
            baseline_duration=baseline_duration,
        )
        busy = machine_busy_map.get(m_id, [])
        start_t = find_earliest_slot(busy, earliest_ready, dur)
        end_t = round(start_t + dur, 4)

        reassigned = m_id != planned_machine
        if reassigned:
            reason = (
                "ORIGINAL_MACHINE_UNAVAILABLE_AT_READY_TIME"
                if orig_outage_blocking
                else "ALTERNATE_MACHINE_EARLIER_COMPLETION"
            )
        else:
            reason = "ORIGINAL_MACHINE_STILL_FEASIBLE"

        candidates.append(
            MachineCandidateScore(
                machine_id=m_id,
                feasible_start=start_t,
                processing_time=dur,
                feasible_end=end_t,
                compatibility_score=round(float(compat_score), 4),
                reassigned_from_original=reassigned,
                reassignment_reason=reason,
                estimation_source=est_src,
            )
        )

    candidates.sort(
        key=lambda c: (
            c.feasible_end,
            c.processing_time,
            -c.compatibility_score,
            0 if not c.reassigned_from_original else 1,
            c.machine_id,
        )
    )
    return candidates
