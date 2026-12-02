"""Precedence-preserving Order Crossover (POX) and Machine Assignment Crossover."""

import random
from typing import Any, Dict, List, Set, Tuple

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.repair import repair_chromosome
from src.scheduling.precedence_manager import PrecedenceManager


def _pox_sequence(
    seq1: List[str],
    seq2: List[str],
    operations: Dict[str, Dict[str, Any]],
    rng: random.Random,
) -> List[str]:
    """Precedence-Preserving Order Crossover preserving exact positions of selected orders."""
    order_ids = sorted({str(operations[op_id]["order_id"]) for op_id in seq1})
    if len(order_ids) >= 2:
        k = rng.randint(1, len(order_ids) - 1)
        chosen_orders = set(rng.sample(order_ids, k))
    else:
        # Single-order fallback: take prefix slice from seq1, rest from seq2
        cut = max(1, len(seq1) // 2)
        kept = seq1[:cut]
        kept_set = set(kept)
        return kept + [op for op in seq2 if op not in kept_set]

    n = len(seq1)
    child: List[str] = [""] * n
    placed: Set[str] = set()
    for idx, op_id in enumerate(seq1):
        if str(operations[op_id]["order_id"]) in chosen_orders:
            child[idx] = op_id
            placed.add(op_id)

    fill_iter = (op_id for op_id in seq2 if op_id not in placed)
    for idx in range(n):
        if not child[idx]:
            child[idx] = next(fill_iter)
    return child


def crossover_chromosomes(
    parent1: ScheduleChromosome,
    parent2: ScheduleChromosome,
    operations: Dict[str, Dict[str, Any]],
    compatibility_map: Dict[str, Set[str]],
    precedence_manager: PrecedenceManager,
    rng: random.Random,
    crossover_probability: float = 0.80,
) -> Tuple[ScheduleChromosome, ScheduleChromosome]:
    """Generate two valid repaired offspring using POX sequence crossover + uniform machine crossover."""
    if rng.random() > crossover_probability:
        return (
            ScheduleChromosome(list(parent1.operation_sequence), dict(parent1.machine_assignment)),
            ScheduleChromosome(list(parent2.operation_sequence), dict(parent2.machine_assignment)),
        )

    seq1 = _pox_sequence(parent1.operation_sequence, parent2.operation_sequence, operations, rng)
    seq2 = _pox_sequence(parent2.operation_sequence, parent1.operation_sequence, operations, rng)

    m1: Dict[str, str] = {}
    m2: Dict[str, str] = {}
    for op_id in sorted(operations.keys()):
        if rng.random() < 0.5:
            m1[op_id] = parent1.machine_assignment[op_id]
            m2[op_id] = parent2.machine_assignment[op_id]
        else:
            m1[op_id] = parent2.machine_assignment[op_id]
            m2[op_id] = parent1.machine_assignment[op_id]

    op_set = set(operations.keys())
    child1 = repair_chromosome(
        ScheduleChromosome(operation_sequence=seq1, machine_assignment=m1),
        expected_operations=op_set,
        compatibility_map=compatibility_map,
        precedence_manager=precedence_manager,
    )
    child2 = repair_chromosome(
        ScheduleChromosome(operation_sequence=seq2, machine_assignment=m2),
        expected_operations=op_set,
        compatibility_map=compatibility_map,
        precedence_manager=precedence_manager,
    )
    return child1, child2
