"""Active precedence-safe FJSP Chromosome Decoder producing Phase 7 BuiltSchedule objects."""

import time
from typing import Any, Dict, List, Set, Tuple

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.schedule_builder import BuiltSchedule, ScheduledOperation


def _find_earliest_machine_slot(
    occupied_intervals: List[Tuple[float, float]],
    earliest_ready: float,
    duration: float,
) -> float:
    """Find earliest valid idle slot >= earliest_ready on a machine without overlapping existing jobs."""
    candidate_start = float(earliest_ready)
    for busy_start, busy_end in sorted(occupied_intervals, key=lambda pair: (pair[0], pair[1])):
        if candidate_start + duration <= busy_start + 1e-9:
            return round(candidate_start, 4)
        if candidate_start < busy_end:
            candidate_start = busy_end
    return round(candidate_start, 4)


def decode_chromosome(
    chromosome: ScheduleChromosome,
    machines: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
    operations: Dict[str, Dict[str, Any]],
    precedence_manager: PrecedenceManager,
    compatibility_map: Dict[str, Set[str]],
    estimator: Any,
    schedule_id: str = "SCH_GA",
    scenario_id: str = "SC001",
    algorithm: str = "GA",
    schedule_version: int = 1,
) -> BuiltSchedule:
    """Decode a chromosome into a gap-aware feasible FJSP BuiltSchedule reusing Phase 7 models."""
    t_start = time.perf_counter()

    machine_intervals: Dict[str, List[Tuple[float, float]]] = {m_id: [] for m_id in machines}
    scheduled_end_times: Dict[str, float] = {}
    scheduled_ops: List[ScheduledOperation] = []
    fallback_count = 0

    remaining_order = list(chromosome.operation_sequence)
    total_ops = len(operations)

    if len(remaining_order) != total_ops or set(remaining_order) != set(operations.keys()):
        raise ValueError("Chromosome operation_sequence does not match exact factory operations set.")

    while remaining_order:
        ready_set = set(precedence_manager.get_ready_operations(scheduled_end_times))
        if not ready_set:
            raise RuntimeError("Decoder deadlock: unscheduled operations exist with no ready operations.")

        # Select the first ready operation in chromosome gene order
        selected_op_id = None
        for op_id in remaining_order:
            if op_id in ready_set:
                selected_op_id = op_id
                break
        if selected_op_id is None:
            raise RuntimeError("Failed to find ready operation in chromosome sequence.")
        remaining_order.remove(selected_op_id)

        assigned_machine = chromosome.machine_assignment.get(selected_op_id)
        if assigned_machine not in compatibility_map.get(selected_op_id, set()):
            raise ValueError(
                f"Chromosome assigned incompatible machine {assigned_machine!r} to {selected_op_id}."
            )

        op_record = operations[selected_op_id]
        order_id = str(op_record["order_id"])
        release_t = float(orders[order_id]["release_time"])
        earliest_ready = precedence_manager.earliest_precedence_ready_time(
            selected_op_id, release_t, scheduled_end_times
        )

        dur_est = estimator.estimate(selected_op_id, assigned_machine)
        duration = float(dur_est.processing_time)
        start_time = _find_earliest_machine_slot(
            machine_intervals[assigned_machine],
            earliest_ready=earliest_ready,
            duration=duration,
        )
        end_time = round(start_time + duration, 4)

        machine_intervals[assigned_machine].append((start_time, end_time))
        scheduled_end_times[selected_op_id] = end_time
        if dur_est.fallback_used:
            fallback_count += 1

        scheduled_ops.append(
            ScheduledOperation(
                schedule_id=schedule_id,
                scenario_id=scenario_id,
                operation_id=selected_op_id,
                order_id=order_id,
                machine_id=assigned_machine,
                start_time=start_time,
                end_time=end_time,
                processing_time=duration,
                setup_time=float(op_record["setup_time"]),
                scheduling_algorithm=algorithm,
                assignment_status="PLANNED",
                estimation_source=dur_est.estimation_source,
                fallback_used=dur_est.fallback_used,
            )
        )

    runtime_sec = round(time.perf_counter() - t_start, 6)
    return BuiltSchedule(
        schedule_id=schedule_id,
        scenario_id=scenario_id,
        algorithm=algorithm,
        machine_strategy="ga_assigned",
        schedule_version=schedule_version,
        operations=scheduled_ops,
        runtime_seconds=runtime_sec,
        fallback_count=fallback_count,
    )
