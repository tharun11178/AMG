"""Operation-level schedule diffing between original pre-disruption and repaired schedules."""

from dataclasses import dataclass
from typing import Dict, List, Sequence

from src.scheduling.schedule_builder import ScheduledOperation

_CHANGE_EPS = 1e-3


@dataclass(frozen=True)
class OperationChangeRecord:
    """Operation-level schedule comparison between baseline and repaired schedules."""

    operation_id: str
    order_id: str
    old_machine_id: str
    new_machine_id: str
    old_start_time: float
    new_start_time: float
    old_end_time: float
    new_end_time: float
    start_shift: float
    end_shift: float
    machine_changed: bool
    start_time_changed: bool
    end_time_changed: bool
    moved_operation: bool


@dataclass
class ScheduleDiffSummary:
    """Structured collection of operation-level schedule changes."""

    method_name: str
    total_operations: int
    changed_operations_count: int
    unchanged_operations_count: int
    machine_reassignments_count: int
    start_time_changes_count: int
    end_time_changes_count: int
    changed_operation_ids: List[str]
    machine_reassigned_ids: List[str]
    records: List[OperationChangeRecord]


def analyze_schedule_changes(
    method_name: str,
    baseline_ops: Sequence[ScheduledOperation],
    repaired_ops: Sequence[ScheduledOperation],
) -> ScheduleDiffSummary:
    """Compute exact per-operation machine and timing deviations from baseline_ops."""
    base_by_op = {op.operation_id: op for op in baseline_ops}
    rep_by_op = {op.operation_id: op for op in repaired_ops}
    if set(base_by_op) != set(rep_by_op):
        raise ValueError("Baseline and repaired schedules must cover the exact same operation IDs.")

    records: List[OperationChangeRecord] = []
    changed_ids: List[str] = []
    reassigned_ids: List[str] = []
    start_changes = 0
    end_changes = 0

    for op_id in sorted(base_by_op):
        b = base_by_op[op_id]
        r = rep_by_op[op_id]
        s_shift = round(float(r.start_time) - float(b.start_time), 4)
        e_shift = round(float(r.end_time) - float(b.end_time), 4)
        m_changed = r.machine_id != b.machine_id
        s_changed = abs(s_shift) > _CHANGE_EPS
        e_changed = abs(e_shift) > _CHANGE_EPS
        moved = m_changed or s_changed or e_changed

        if moved:
            changed_ids.append(op_id)
        if m_changed:
            reassigned_ids.append(op_id)
        if s_changed:
            start_changes += 1
        if e_changed:
            end_changes += 1

        records.append(
            OperationChangeRecord(
                operation_id=op_id,
                order_id=r.order_id,
                old_machine_id=b.machine_id,
                new_machine_id=r.machine_id,
                old_start_time=round(float(b.start_time), 4),
                new_start_time=round(float(r.start_time), 4),
                old_end_time=round(float(b.end_time), 4),
                new_end_time=round(float(r.end_time), 4),
                start_shift=s_shift,
                end_shift=e_shift,
                machine_changed=m_changed,
                start_time_changed=s_changed,
                end_time_changed=e_changed,
                moved_operation=moved,
            )
        )

    total = len(records)
    changed_count = len(changed_ids)
    return ScheduleDiffSummary(
        method_name=method_name,
        total_operations=total,
        changed_operations_count=changed_count,
        unchanged_operations_count=total - changed_count,
        machine_reassignments_count=len(reassigned_ids),
        start_time_changes_count=start_changes,
        end_time_changes_count=end_changes,
        changed_operation_ids=changed_ids,
        machine_reassigned_ids=reassigned_ids,
        records=records,
    )
