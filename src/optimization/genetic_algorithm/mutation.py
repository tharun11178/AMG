"""Constraint-safe sequence and compatible-machine mutation operators."""

import random
from typing import Dict, Set

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.repair import repair_chromosome
from src.scheduling.precedence_manager import PrecedenceManager


def mutate_sequence(
    chromosome: ScheduleChromosome,
    expected_operations: Set[str],
    compatibility_map: Dict[str, Set[str]],
    precedence_manager: PrecedenceManager,
    rng: random.Random,
) -> ScheduleChromosome:
    """Mutate operation sequence via swap or insertion followed by precedence-preserving repair."""
    seq = list(chromosome.operation_sequence)
    if len(seq) >= 2:
        if rng.random() < 0.5:
            i, j = rng.sample(range(len(seq)), 2)
            seq[i], seq[j] = seq[j], seq[i]
        else:
            src = rng.randrange(len(seq))
            dst = rng.randrange(len(seq))
            op = seq.pop(src)
            seq.insert(dst, op)

    mutated = ScheduleChromosome(
        operation_sequence=seq,
        machine_assignment=dict(chromosome.machine_assignment),
        repair_count=chromosome.repair_count,
        repair_notes=list(chromosome.repair_notes),
    )
    return repair_chromosome(mutated, expected_operations, compatibility_map, precedence_manager)


def mutate_machine_assignment(
    chromosome: ScheduleChromosome,
    compatibility_map: Dict[str, Set[str]],
    rng: random.Random,
) -> ScheduleChromosome:
    """Reassign one flexible operation to a different compatible machine."""
    flexible_ops = sorted(op_id for op_id, mset in compatibility_map.items() if len(mset) > 1)
    if not flexible_ops:
        return chromosome.copy()

    chosen_op = rng.choice(flexible_ops)
    current_m = chromosome.machine_assignment.get(chosen_op)
    alternatives = sorted(m for m in compatibility_map[chosen_op] if m != current_m)
    if not alternatives:
        return chromosome.copy()

    new_machines = dict(chromosome.machine_assignment)
    new_machines[chosen_op] = rng.choice(alternatives)
    return ScheduleChromosome(
        operation_sequence=list(chromosome.operation_sequence),
        machine_assignment=new_machines,
        repair_count=chromosome.repair_count,
        repair_notes=list(chromosome.repair_notes),
    )


def mutate_chromosome(
    chromosome: ScheduleChromosome,
    expected_operations: Set[str],
    compatibility_map: Dict[str, Set[str]],
    precedence_manager: PrecedenceManager,
    rng: random.Random,
    mutation_probability: float = 0.15,
) -> ScheduleChromosome:
    """Independently apply sequence mutation and compatible machine mutation."""
    out = chromosome.copy()
    if rng.random() < mutation_probability:
        out = mutate_sequence(out, expected_operations, compatibility_map, precedence_manager, rng)
    if rng.random() < mutation_probability:
        out = mutate_machine_assignment(out, compatibility_map, rng)
    return out
