"""Schedule stability and deviation metrics for evaluating schedule nervousness."""

from dataclasses import dataclass
import math
import statistics

from src.rescheduling.schedule_change_analyzer import ScheduleDiffSummary


@dataclass(frozen=True)
class ScheduleStabilityMetrics:
    """Quantitative stability indicators contrasting schedule changes and nervousness."""

    method_name: str
    total_operations: int
    movable_operations_count: int
    changed_operations_count: int
    machine_reassignments_count: int
    operation_change_rate: float
    movable_change_rate: float
    machine_reassignment_rate: float
    schedule_stability_index: float
    total_abs_start_shift: float
    mean_abs_start_shift: float
    max_abs_start_shift: float
    rms_start_shift: float
    total_abs_end_shift: float


def compute_schedule_stability(
    diff: ScheduleDiffSummary,
    movable_operations_count: int,
) -> ScheduleStabilityMetrics:
    """Compute stability index, change rates, and RMS timing deviation from ScheduleDiffSummary."""
    total = max(1, diff.total_operations)
    movable = max(1, movable_operations_count)
    abs_starts = [abs(r.start_shift) for r in diff.records]
    abs_ends = [abs(r.end_shift) for r in diff.records]

    op_change_rate = round(diff.changed_operations_count / total, 6)
    movable_change_rate = round(diff.changed_operations_count / movable, 6)
    m_reassign_rate = round(diff.machine_reassignments_count / total, 6)
    stability_idx = round(max(0.0, 1.0 - op_change_rate), 6)
    rms_start = round(math.sqrt(sum(v * v for v in abs_starts) / total), 4)

    return ScheduleStabilityMetrics(
        method_name=diff.method_name,
        total_operations=diff.total_operations,
        movable_operations_count=movable_operations_count,
        changed_operations_count=diff.changed_operations_count,
        machine_reassignments_count=diff.machine_reassignments_count,
        operation_change_rate=op_change_rate,
        movable_change_rate=movable_change_rate,
        machine_reassignment_rate=m_reassign_rate,
        schedule_stability_index=stability_idx,
        total_abs_start_shift=round(sum(abs_starts), 4),
        mean_abs_start_shift=round(statistics.mean(abs_starts) if abs_starts else 0.0, 4),
        max_abs_start_shift=round(max(abs_starts) if abs_starts else 0.0, 4),
        rms_start_shift=rms_start,
        total_abs_end_shift=round(sum(abs_ends), 4),
    )
