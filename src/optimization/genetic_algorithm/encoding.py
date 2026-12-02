"""Chromosome encoding helpers (from BuiltSchedule or randomized valid generation)."""

import random
from typing import Dict, List, Set

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.schedule_builder import BuiltSchedule


def encode_schedule_to_chromosome(built: BuiltSchedule) -> ScheduleChromosome:
    """Convert an existing feasible schedule (e.g., Phase 7 FCFS/SPT/EDD/Priority) into a chromosome."""
    ordered_ops = sorted(built.operations, key=lambda item: (item.start_time, item.end_time, item.operation_id))
    operation_sequence = [op.operation_id for op in ordered_ops]
    machine_assignment = {op.operation_id: op.machine_id for op in ordered_ops}
    return ScheduleChromosome(
        operation_sequence=operation_sequence,
        machine_assignment=machine_assignment,
    )


def generate_random_topological_sequence(
    operation_ids: Set[str],
    precedence_manager: PrecedenceManager,
    rng: random.Random,
) -> List[str]:
    """Sample a uniformly valid random topological ordering of operations via Kahn's algorithm."""
    in_degree: Dict[str, int] = {
        op_id: len(precedence_manager.get_predecessors(op_id) & operation_ids)
        for op_id in sorted(operation_ids)
    }
    ready = sorted([op_id for op_id, deg in in_degree.items() if deg == 0])
    result: List[str] = []

    while ready:
        chosen = rng.choice(ready)
        ready.remove(chosen)
        result.append(chosen)
        for succ in sorted(precedence_manager.get_successors(chosen)):
            if succ in in_degree:
                in_degree[succ] -= 1
                if in_degree[succ] == 0:
                    ready.append(succ)

    if len(result) != len(operation_ids):
        raise ValueError("Cannot generate valid sequence: cycle in precedence DAG.")
    return result


def generate_random_machine_assignment(
    operation_ids: Set[str],
    compatibility_map: Dict[str, Set[str]],
    rng: random.Random,
) -> Dict[str, str]:
    """Randomly pick one compatible machine per operation."""
    assignment: Dict[str, str] = {}
    for op_id in sorted(operation_ids):
        choices = sorted(compatibility_map.get(op_id, set()))
        if not choices:
            raise ValueError(f"Operation {op_id} has zero compatible machines.")
        assignment[op_id] = rng.choice(choices)
    return assignment


def create_random_valid_chromosome(
    operation_ids: Set[str],
    compatibility_map: Dict[str, Set[str]],
    precedence_manager: PrecedenceManager,
    rng: random.Random,
) -> ScheduleChromosome:
    """Create a complete random chromosome strictly respecting precedence and compatibility."""
    return ScheduleChromosome(
        operation_sequence=generate_random_topological_sequence(operation_ids, precedence_manager, rng),
        machine_assignment=generate_random_machine_assignment(operation_ids, compatibility_map, rng),
    )
