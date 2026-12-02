"""Operation state classification at decision time t_resched."""

from dataclasses import dataclass
from typing import Dict, List, Sequence

from src.rescheduling.graph_impact_analyzer import GraphImpactReport
from src.rescheduling.rescheduling_config import (
    OP_STATUS_AFFECTED_UNFINISHED,
    OP_STATUS_COMPLETED,
    OP_STATUS_IN_PROGRESS_UNAFFECTED,
    OP_STATUS_INTERRUPTED_ACTIVE,
    OP_STATUS_UNAFFECTED_UNFINISHED,
)
from src.scheduling.schedule_builder import ScheduledOperation

_EPS = 1e-6


@dataclass(frozen=True)
class ClassifiedOperation:
    """Snapshot of one operation's execution status and elapsed work at decision time."""

    operation_id: str
    order_id: str
    planned_machine_id: str
    planned_start: float
    planned_end: float
    planned_duration: float
    status: str
    movable: bool
    initially_frozen: bool
    elapsed_work: float
    remaining_work_if_same_machine: float
    extra_delay: float
    classification_reason: str


@dataclass
class OperationClassificationResult:
    """Partition of all schedule operations at rescheduling decision time."""

    rescheduling_time: float
    interruption_policy: str
    by_operation: Dict[str, ClassifiedOperation]
    completed_ops: List[str]
    in_progress_unaffected_ops: List[str]
    interrupted_active_ops: List[str]
    affected_unfinished_ops: List[str]
    unaffected_unfinished_ops: List[str]


def classify_operations_at_reschedule_time(
    baseline_ops: Sequence[ScheduledOperation],
    impact_report: GraphImpactReport,
) -> OperationClassificationResult:
    """Classify every operation cleanly as completed, running-unaffected, interrupted, affected, or unaffected."""
    t_resched = float(impact_report.rescheduling_time)
    policy = impact_report.interruption_policy

    by_op: Dict[str, ClassifiedOperation] = {}
    completed: List[str] = []
    in_prog_unaff: List[str] = []
    interrupted: List[str] = []
    affected_unfin: List[str] = []
    unaffected_unfin: List[str] = []

    for op in sorted(baseline_ops, key=lambda x: (x.start_time, x.operation_id)):
        op_id = op.operation_id
        planned_dur = max(0.0, float(op.end_time) - float(op.start_time))
        extra_delay = sum(d for d, _ in impact_report.processing_delays.get(op_id, []))
        effective_planned_end = float(op.end_time) + extra_delay
        is_impacted = op_id in impact_report.impacted_ops
        is_directly_affected = op_id in impact_report.directly_affected_ops

        # Case 1: Completed strictly at or before t_resched (including any pre-t_resched delay)
        if effective_planned_end <= t_resched + _EPS:
            status = OP_STATUS_COMPLETED
            movable = False
            initially_frozen = False
            elapsed = round(planned_dur, 4)
            rem = 0.0
            reason = "Finished at/before rescheduling time"
            completed.append(op_id)

        # Case 2: Started before t_resched and finishes after t_resched
        elif float(op.start_time) < t_resched - _EPS:
            # Did a disruption directly hit this mid-flight operation?
            if is_directly_affected and policy != "NON_PREEMPTIVE":
                status = OP_STATUS_INTERRUPTED_ACTIVE
                movable = True
                initially_frozen = False
                raw_elapsed = max(0.0, t_resched - float(op.start_time))
                if policy == "PREEMPTIVE_RESUME":
                    elapsed = round(min(planned_dur, raw_elapsed), 4)
                    rem = round(max(0.0, planned_dur - elapsed) + extra_delay, 4)
                    reason = f"Interrupted active operation under {policy} (elapsed={elapsed}m preserved on same machine)"
                else:  # RESTART
                    elapsed = 0.0
                    rem = round(planned_dur + extra_delay, 4)
                    reason = f"Interrupted active operation under {policy} (progress lost, full duration required)"
                interrupted.append(op_id)
            else:
                # Unaffected machine or NON_PREEMPTIVE running op or mid-flight delayed op that stays on its machine
                if is_directly_affected and extra_delay > _EPS:
                    # Mid-flight PROCESSING_DELAY on an active op: cannot change machine mid-cut, finishes at extended end
                    status = OP_STATUS_IN_PROGRESS_UNAFFECTED
                    movable = False
                    initially_frozen = False
                    elapsed = round(max(0.0, t_resched - float(op.start_time)), 4)
                    rem = round(max(0.0, effective_planned_end - t_resched), 4)
                    reason = "Mid-flight operation with processing delay continues on current machine"
                else:
                    status = OP_STATUS_IN_PROGRESS_UNAFFECTED
                    movable = False
                    initially_frozen = False
                    elapsed = round(max(0.0, t_resched - float(op.start_time)), 4)
                    rem = round(max(0.0, float(op.end_time) - t_resched), 4)
                    reason = (
                        "Running operation finishes non-preemptively on current machine"
                        if is_directly_affected
                        else "Running mid-flight on unaffected machine; preserved undisturbed"
                    )
                in_prog_unaff.append(op_id)

        # Case 3: Planned to start at or after t_resched
        elif is_impacted:
            status = OP_STATUS_AFFECTED_UNFINISHED
            movable = True
            initially_frozen = False
            elapsed = 0.0
            rem = round(planned_dur + extra_delay, 4)
            rec = impact_report.impact_records[op_id]
            reason = f"Unfinished operation impacted ({rec.impact_reason})"
            affected_unfin.append(op_id)
        else:
            status = OP_STATUS_UNAFFECTED_UNFINISHED
            movable = True
            initially_frozen = True
            elapsed = 0.0
            rem = round(planned_dur, 4)
            reason = "Unaffected unfinished operation; initially frozen to maximize schedule stability"
            unaffected_unfin.append(op_id)

        by_op[op_id] = ClassifiedOperation(
            operation_id=op_id,
            order_id=op.order_id,
            planned_machine_id=op.machine_id,
            planned_start=round(float(op.start_time), 4),
            planned_end=round(float(op.end_time), 4),
            planned_duration=round(planned_dur, 4),
            status=status,
            movable=movable,
            initially_frozen=initially_frozen,
            elapsed_work=elapsed,
            remaining_work_if_same_machine=rem,
            extra_delay=round(extra_delay, 4),
            classification_reason=reason,
        )

    return OperationClassificationResult(
        rescheduling_time=round(t_resched, 4),
        interruption_policy=policy,
        by_operation=by_op,
        completed_ops=completed,
        in_progress_unaffected_ops=in_prog_unaff,
        interrupted_active_ops=interrupted,
        affected_unfinished_ops=affected_unfin,
        unaffected_unfinished_ops=unaffected_unfin,
    )
