"""Step-by-step Flexible Job Shop schedule construction engine."""

from dataclasses import asdict, dataclass
import time
from typing import Any, Dict, List, Tuple

import networkx as nx

from src.manufacturing_genome.graph_schema import NODE_TYPE_OPERATION, REL_CAN_RUN_ON, make_node_id
from src.scheduling.machine_selector import select_machine_for_operation
from src.scheduling.operation_selector import select_next_operation
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.processing_time_estimator import ProcessingTimeEstimator


@dataclass(frozen=True)
class ScheduledOperation:
    """Single scheduled operation placement with full provenance."""

    schedule_id: str
    scenario_id: str
    operation_id: str
    order_id: str
    machine_id: str
    start_time: float
    end_time: float
    processing_time: float
    setup_time: float
    scheduling_algorithm: str
    assignment_status: str
    estimation_source: str
    fallback_used: bool

    def to_schema_dict(self) -> Dict[str, Any]:
        """Return exact 6-column dict matching Phase 3 schedule_operations_schema.json."""
        return {
            "schedule_id": self.schedule_id,
            "operation_id": self.operation_id,
            "machine_id": self.machine_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "status": self.assignment_status,
        }

    def to_detailed_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class BuiltSchedule:
    """Container holding a generated schedule and construction diagnostics."""

    schedule_id: str
    scenario_id: str
    algorithm: str
    machine_strategy: str
    schedule_version: int
    operations: List[ScheduledOperation]
    runtime_seconds: float
    fallback_count: int


def extract_compatibility_from_graph(
    graph: nx.DiGraph,
) -> Dict[str, List[Tuple[str, float]]]:
    """Read compatible (machine_id, compatibility_score) pairs from Manufacturing Genome."""
    compat_map: Dict[str, List[Tuple[str, float]]] = {}
    for node_id, attrs in graph.nodes(data=True):
        if attrs.get("node_type") != NODE_TYPE_OPERATION:
            continue
        op_id = str(attrs["entity_id"])
        machines_list: List[Tuple[str, float]] = []
        for _, target_node, edge_attrs in graph.out_edges(node_id, data=True):
            if edge_attrs.get("relationship") == REL_CAN_RUN_ON and edge_attrs.get("compatible") is True:
                m_id = str(graph.nodes[target_node]["entity_id"])
                score = float(edge_attrs.get("compatibility_score", 0.5))
                machines_list.append((m_id, score))
        compat_map[op_id] = sorted(machines_list, key=lambda x: x[0])
    return compat_map


def build_schedule(
    schedule_id: str,
    scenario_id: str,
    algorithm: str,
    machine_strategy: str,
    schedule_version: int,
    machines: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
    operations: Dict[str, Dict[str, Any]],
    precedence_manager: PrecedenceManager,
    compatibility_map: Dict[str, List[Tuple[str, float]]],
    estimator: ProcessingTimeEstimator,
) -> BuiltSchedule:
    """Construct a baseline FJSP schedule using dispatching and machine-assignment heuristics."""
    t_start = time.perf_counter()

    machine_available_time: Dict[str, float] = {m_id: 0.0 for m_id in machines}
    scheduled_end_times: Dict[str, float] = {}
    scheduled_ops: List[ScheduledOperation] = []
    fallback_count = 0

    # Precompute minimum estimated duration per operation for SPT dispatching
    min_durations: Dict[str, float] = {}
    for op_id in operations:
        compat = compatibility_map.get(op_id, [])
        if not compat:
            raise ValueError(f"Operation {op_id} has no compatible machines.")
        min_durations[op_id] = min(estimator.estimate(op_id, m_id).processing_time for m_id, _ in compat)

    total_ops = len(operations)
    while len(scheduled_ops) < total_ops:
        ready_ops = precedence_manager.get_ready_operations(scheduled_end_times)
        if not ready_ops:
            raise RuntimeError("Deadlock: unscheduled operations remain, but none are precedence-ready (possible cycle).")

        earliest_ready_times: Dict[str, float] = {}
        for op_id in ready_ops:
            order_id = str(operations[op_id]["order_id"])
            release_t = float(orders[order_id]["release_time"])
            earliest_ready_times[op_id] = precedence_manager.earliest_precedence_ready_time(
                op_id, release_t, scheduled_end_times
            )

        selected_op_id = select_next_operation(
            algorithm=algorithm,
            ready_ops=ready_ops,
            operations=operations,
            orders=orders,
            earliest_ready_times=earliest_ready_times,
            min_durations=min_durations,
        )

        assignment = select_machine_for_operation(
            operation_id=selected_op_id,
            op_ready_time=earliest_ready_times[selected_op_id],
            compatible_machines=compatibility_map[selected_op_id],
            machine_available_time=machine_available_time,
            estimator=estimator,
            strategy=machine_strategy,
        )

        # Update machine availability & predecessor completion state
        machine_available_time[assignment.machine_id] = assignment.end_time
        scheduled_end_times[selected_op_id] = assignment.end_time
        if assignment.duration_estimate.fallback_used:
            fallback_count += 1

        op_record = operations[selected_op_id]
        scheduled_ops.append(
            ScheduledOperation(
                schedule_id=schedule_id,
                scenario_id=scenario_id,
                operation_id=selected_op_id,
                order_id=str(op_record["order_id"]),
                machine_id=assignment.machine_id,
                start_time=assignment.start_time,
                end_time=assignment.end_time,
                processing_time=assignment.duration_estimate.processing_time,
                setup_time=float(op_record["setup_time"]),
                scheduling_algorithm=algorithm.upper(),
                assignment_status="PLANNED",
                estimation_source=assignment.duration_estimate.estimation_source,
                fallback_used=assignment.duration_estimate.fallback_used,
            )
        )

    runtime_sec = round(time.perf_counter() - t_start, 6)
    return BuiltSchedule(
        schedule_id=schedule_id,
        scenario_id=scenario_id,
        algorithm=algorithm.upper(),
        machine_strategy=machine_strategy,
        schedule_version=schedule_version,
        operations=scheduled_ops,
        runtime_seconds=runtime_sec,
        fallback_count=fallback_count,
    )
