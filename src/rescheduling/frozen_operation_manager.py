"""Manages immutable completed/running operations, frozen candidates, and controlled unfreezing."""

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Set, Tuple

from src.rescheduling.affected_operation_selector import (
    ClassifiedOperation,
    OperationClassificationResult,
)
from src.rescheduling.rescheduling_config import (
    OP_STATUS_COMPLETED,
    OP_STATUS_IN_PROGRESS_UNAFFECTED,
)
from src.scheduling.schedule_builder import ScheduledOperation


@dataclass(frozen=True)
class UnfreezeRecord:
    """Audit record documenting why an initially frozen operation entered the repair set."""

    operation_id: str
    expansion_round: int
    unfreeze_reason: str
    conflicting_with: Tuple[str, ...]


@dataclass
class FrozenOperationManager:
    """Tracks immutable, frozen, and repairable operation sets during selective rescheduling."""

    baseline_by_op: Dict[str, ScheduledOperation]
    classification: OperationClassificationResult
    immutable_ops: Dict[str, ScheduledOperation] = field(default_factory=dict)
    frozen_ops: Dict[str, ScheduledOperation] = field(default_factory=dict)
    repair_set: Set[str] = field(default_factory=set)
    unfreeze_history: List[UnfreezeRecord] = field(default_factory=list)

    @classmethod
    def from_classification(
        cls,
        baseline_ops: Sequence[ScheduledOperation],
        classification: OperationClassificationResult,
    ) -> "FrozenOperationManager":
        by_op = {op.operation_id: op for op in baseline_ops}
        immutable: Dict[str, ScheduledOperation] = {}
        frozen: Dict[str, ScheduledOperation] = {}
        repair_set: Set[str] = set()

        for op_id, c in classification.by_operation.items():
            base_op = by_op[op_id]
            if c.status == OP_STATUS_COMPLETED:
                immutable[op_id] = base_op
            elif c.status == OP_STATUS_IN_PROGRESS_UNAFFECTED:
                # Mid-flight operation stays on its current machine; reflect any mid-flight delay in end_time
                actual_end = round(float(base_op.end_time) + float(c.extra_delay), 4)
                immutable[op_id] = ScheduledOperation(
                    schedule_id=base_op.schedule_id,
                    scenario_id=base_op.scenario_id,
                    operation_id=base_op.operation_id,
                    order_id=base_op.order_id,
                    machine_id=base_op.machine_id,
                    start_time=round(float(base_op.start_time), 4),
                    end_time=actual_end,
                    processing_time=round(actual_end - float(base_op.start_time), 4),
                    setup_time=base_op.setup_time,
                    scheduling_algorithm=base_op.scheduling_algorithm,
                    assignment_status=base_op.assignment_status,
                    estimation_source=base_op.estimation_source,
                    fallback_used=base_op.fallback_used,
                )
            elif c.initially_frozen:
                frozen[op_id] = base_op
            else:
                repair_set.add(op_id)

        return cls(
            baseline_by_op=by_op,
            classification=classification,
            immutable_ops=immutable,
            frozen_ops=frozen,
            repair_set=repair_set,
        )

    def unfreeze_operations(
        self,
        op_ids: Sequence[str],
        expansion_round: int,
        reason: str,
        conflicting_with: Sequence[str] = (),
    ) -> List[str]:
        """Move selected frozen operations into the repair set with explicit audit logging."""
        newly_unfrozen: List[str] = []
        conflict_tuple = tuple(sorted(set(conflicting_with)))
        for op_id in sorted(set(op_ids)):
            if op_id in self.frozen_ops:
                self.frozen_ops.pop(op_id)
                self.repair_set.add(op_id)
                self.unfreeze_history.append(
                    UnfreezeRecord(
                        operation_id=op_id,
                        expansion_round=expansion_round,
                        unfreeze_reason=reason,
                        conflicting_with=conflict_tuple,
                    )
                )
                newly_unfrozen.append(op_id)
        return newly_unfrozen

    def get_fixed_ops_for_selective(self) -> Dict[str, ScheduledOperation]:
        """Return all operations whose (machine, start, end) are fixed for selective repair."""
        fixed = dict(self.immutable_ops)
        fixed.update(self.frozen_ops)
        return fixed

    def get_fixed_ops_for_full(self) -> Dict[str, ScheduledOperation]:
        """Return only truly immutable (completed + running-unaffected) ops for full rescheduling."""
        return dict(self.immutable_ops)

    def get_full_movable_ops(self) -> Set[str]:
        """Return all unfinished/interrupted operations movable in Full Rescheduling."""
        return set(self.classification.by_operation.keys()) - set(self.immutable_ops.keys())

    def snapshot_counts(self) -> Dict[str, int]:
        return {
            "total_operations": len(self.baseline_by_op),
            "immutable_operations": len(self.immutable_ops),
            "completed_operations": len(self.classification.completed_ops),
            "in_progress_unaffected_operations": len(self.classification.in_progress_unaffected_ops),
            "frozen_operations": len(self.frozen_ops),
            "repair_set_operations": len(self.repair_set),
            "expanded_via_unfreeze_count": len(self.unfreeze_history),
        }
