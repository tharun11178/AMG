"""Deterministic chromosome repair mechanism ensuring completeness, compatibility, & precedence."""

from collections import deque
from typing import Dict, List, Set

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.scheduling.precedence_manager import PrecedenceManager


def repair_chromosome(
    chromosome: ScheduleChromosome,
    expected_operations: Set[str],
    compatibility_map: Dict[str, Set[str]],
    precedence_manager: PrecedenceManager,
) -> ScheduleChromosome:
    """Repair sequence completeness/duplicates, invalid machines, and precedence order; log repair counts."""
    canonical_ops = sorted(expected_operations)
    for op_id in canonical_ops:
        if not compatibility_map.get(op_id):
            raise ValueError(f"Unrepairable defect: operation {op_id} has zero compatible machines.")

    repairs = 0
    notes: List[str] = list(chromosome.repair_notes)

    # 1. Deduplicate and remove unknown operations; append any missing operations in canonical order
    seen: Set[str] = set()
    cleaned_seq: List[str] = []
    for op_id in chromosome.operation_sequence:
        if op_id not in expected_operations:
            repairs += 1
            notes.append(f"Removed unknown op {op_id}")
            continue
        if op_id in seen:
            repairs += 1
            notes.append(f"Removed duplicate op {op_id}")
            continue
        seen.add(op_id)
        cleaned_seq.append(op_id)

    missing_ops = [op_id for op_id in canonical_ops if op_id not in seen]
    if missing_ops:
        repairs += len(missing_ops)
        notes.append(f"Added {len(missing_ops)} missing ops: {missing_ops[:3]}")
        cleaned_seq.extend(missing_ops)

    # 2. Repair machine assignments
    cleaned_machines: Dict[str, str] = {}
    for op_id in canonical_ops:
        valid_machines = sorted(compatibility_map[op_id])
        assigned = chromosome.machine_assignment.get(op_id)
        if assigned in compatibility_map[op_id]:
            cleaned_machines[op_id] = str(assigned)
        else:
            cleaned_machines[op_id] = valid_machines[0]
            repairs += 1
            notes.append(f"Repaired machine for {op_id}: {assigned!r} -> {valid_machines[0]}")

    # 3. Repair topological precedence order while preserving parent priority ranks where valid
    rank_map = {op_id: idx for idx, op_id in enumerate(cleaned_seq)}
    in_degree: Dict[str, int] = {
        op_id: len(precedence_manager.get_predecessors(op_id) & expected_operations)
        for op_id in canonical_ops
    }
    ready = sorted([op_id for op_id, deg in in_degree.items() if deg == 0], key=lambda op: rank_map[op])
    topo_seq: List[str] = []

    queue = deque(ready)
    while queue:
        # Pick ready operation with earliest rank in original sequence
        best_op = min(queue, key=lambda op: rank_map[op])
        queue.remove(best_op)
        topo_seq.append(best_op)
        for succ in sorted(precedence_manager.get_successors(best_op)):
            if succ in in_degree:
                in_degree[succ] -= 1
                if in_degree[succ] == 0:
                    queue.append(succ)

    if len(topo_seq) != len(canonical_ops):
        raise ValueError("Unrepairable precedence cycle detected in operations graph.")

    if topo_seq != cleaned_seq:
        repairs += 1
        notes.append("Reordered operation_sequence to satisfy topological precedence.")

    return ScheduleChromosome(
        operation_sequence=topo_seq,
        machine_assignment=cleaned_machines,
        repair_count=chromosome.repair_count + repairs,
        repair_notes=notes,
    )
