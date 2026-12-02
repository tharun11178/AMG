"""Independent deterministic Schedule Validator enforcing all Phase 7 constraints."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Set, Tuple

from src.scheduling.schedule_builder import ScheduledOperation

_EPS = 1e-5


@dataclass
class ScheduleValidationReport:
    """Detailed validation outcome separating errors, warnings, and info."""

    schedule_id: str
    algorithm: str
    is_feasible: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def validate_schedule(
    schedule_id: str,
    algorithm: str,
    scheduled_operations: List[ScheduledOperation],
    machines: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
    operations: Dict[str, Dict[str, Any]],
    precedence_edges: List[Tuple[str, str]],
    compatibility_map: Dict[str, Set[str]],
) -> ScheduleValidationReport:
    """Independently verify completeness, duplicates, compatibility, precedence, capacity, release, and durations."""
    errors: List[str] = []
    warnings: List[str] = []

    expected_op_ids = set(operations.keys())
    op_counts = Counter(item.operation_id for item in scheduled_operations)

    # 1. Completeness & Duplicate checks
    missing_ops = sorted(expected_op_ids - set(op_counts.keys()))
    if missing_ops:
        errors.append(f"Missing unscheduled operations ({len(missing_ops)}): {missing_ops[:10]}")

    extra_ops = sorted(set(op_counts.keys()) - expected_op_ids)
    if extra_ops:
        errors.append(f"Unexpected unknown operations ({len(extra_ops)}): {extra_ops[:10]}")

    duplicate_ops = sorted(op_id for op_id, cnt in op_counts.items() if cnt > 1)
    if duplicate_ops:
        errors.append(f"Duplicate scheduled operations ({len(duplicate_ops)}): {duplicate_ops[:10]}")

    by_op: Dict[str, ScheduledOperation] = {}
    by_machine: Dict[str, List[ScheduledOperation]] = defaultdict(list)

    for item in scheduled_operations:
        if item.operation_id not in by_op:
            by_op[item.operation_id] = item
        by_machine[item.machine_id].append(item)

        # 2. Valid machine & compatibility check
        if item.machine_id not in machines:
            errors.append(f"Operation {item.operation_id} assigned to nonexistent machine {item.machine_id}.")
        elif item.machine_id not in compatibility_map.get(item.operation_id, set()):
            errors.append(
                f"Compatibility violation: {item.operation_id} assigned to incompatible machine {item.machine_id}."
            )

        # 3. Valid time & processing duration consistency
        if item.start_time < -_EPS:
            errors.append(f"Negative start_time on {item.operation_id}: {item.start_time}.")
        if item.end_time <= item.start_time:
            errors.append(
                f"Invalid time interval on {item.operation_id}: end_time ({item.end_time}) <= start_time ({item.start_time})."
            )
        if item.processing_time <= 0:
            errors.append(f"Non-positive processing_time on {item.operation_id}: {item.processing_time}.")
        if abs((item.end_time - item.start_time) - item.processing_time) > 1e-3:
            errors.append(
                f"Duration mismatch on {item.operation_id}: end-start={item.end_time - item.start_time:.4f} != processing_time={item.processing_time:.4f}."
            )

        # 4. Order release time constraint
        if item.operation_id in operations:
            order_id = str(operations[item.operation_id]["order_id"])
            release_t = float(orders[order_id]["release_time"])
            if item.start_time + _EPS < release_t:
                errors.append(
                    f"Release time violation on {item.operation_id} (Order {order_id}): start={item.start_time} < release={release_t}."
                )

        if item.fallback_used:
            warnings.append(
                f"Operation {item.operation_id} on {item.machine_id} used fallback duration estimate ({item.processing_time} min)."
            )

    # 5. Operation precedence check (supports multiple predecessors)
    for pred_id, succ_id in precedence_edges:
        if pred_id in by_op and succ_id in by_op:
            pred_end = by_op[pred_id].end_time
            succ_start = by_op[succ_id].start_time
            if succ_start + _EPS < pred_end:
                errors.append(
                    f"Precedence violation: {succ_id} starts at {succ_start} before predecessor {pred_id} finishes at {pred_end}."
                )

    # 6. Machine capacity / no-overlap check
    for machine_id, ops_list in by_machine.items():
        ordered = sorted(ops_list, key=lambda x: (x.start_time, x.end_time))
        for idx in range(len(ordered) - 1):
            curr_op = ordered[idx]
            next_op = ordered[idx + 1]
            if curr_op.end_time - _EPS > next_op.start_time:
                errors.append(
                    f"Machine overlap on {machine_id}: {curr_op.operation_id} [{curr_op.start_time}, {curr_op.end_time}] overlaps {next_op.operation_id} [{next_op.start_time}, {next_op.end_time}]."
                )

    info = {
        "expected_operations": len(expected_op_ids),
        "scheduled_operations": len(scheduled_operations),
        "machines_used": len(by_machine),
        "precedence_edges_checked": len(precedence_edges),
        "fallback_estimates_used": sum(1 for s in scheduled_operations if s.fallback_used),
    }

    return ScheduleValidationReport(
        schedule_id=schedule_id,
        algorithm=algorithm,
        is_feasible=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        info=info,
    )
