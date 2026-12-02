"""Compatible machine assignment strategies for Flexible Job Shop scheduling."""

from dataclasses import dataclass
from typing import Dict, List, Tuple

from src.scheduling.processing_time_estimator import DurationEstimate, ProcessingTimeEstimator


@dataclass(frozen=True)
class MachineAssignment:
    """Selected machine and time placement for a single operation."""

    operation_id: str
    machine_id: str
    start_time: float
    end_time: float
    duration_estimate: DurationEstimate
    compatibility_score: float


def select_machine_for_operation(
    operation_id: str,
    op_ready_time: float,
    compatible_machines: List[Tuple[str, float]],
    machine_available_time: Dict[str, float],
    estimator: ProcessingTimeEstimator,
    strategy: str = "earliest_completion_time",
) -> MachineAssignment:
    """Evaluate all compatible machines and assign the best one per baseline strategy.

    Args:
        compatible_machines: List of (machine_id, compatibility_score) tuples.
        strategy: 'earliest_completion_time' (ECT) or 'earliest_available_machine' (EAM).
    """
    if not compatible_machines:
        raise ValueError(f"Operation {operation_id} has no compatible machines.")

    candidates: List[Tuple[Tuple[float, float, float, str], MachineAssignment]] = []

    for machine_id, compat_score in compatible_machines:
        est = estimator.estimate(operation_id, machine_id)
        m_free = float(machine_available_time.get(machine_id, 0.0))
        start_time = round(max(op_ready_time, m_free), 4)
        end_time = round(start_time + est.processing_time, 4)

        assignment = MachineAssignment(
            operation_id=operation_id,
            machine_id=machine_id,
            start_time=start_time,
            end_time=end_time,
            duration_estimate=est,
            compatibility_score=compat_score,
        )

        if strategy == "earliest_completion_time":
            sort_key = (end_time, start_time, -compat_score, machine_id)
        elif strategy == "earliest_available_machine":
            sort_key = (m_free, end_time, -compat_score, machine_id)
        else:
            raise ValueError(f"Unsupported machine assignment strategy: {strategy!r}")

        candidates.append((sort_key, assignment))

    candidates.sort(key=lambda item: item[0])
    return candidates[0][1]
