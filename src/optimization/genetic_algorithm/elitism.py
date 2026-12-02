"""Elitism preservation operator protecting top feasible individuals across generations."""

from typing import List, Set, Tuple

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.fitness import EvaluatedIndividual


def preserve_elites(
    population: List[EvaluatedIndividual],
    elite_count: int,
    deduplicate: bool = True,
) -> List[ScheduleChromosome]:
    """Sort population by (feasibility, fitness) and copy top elite_count chromosomes."""
    if elite_count <= 0 or not population:
        return []

    ranked = sorted(
        population,
        key=lambda ind: (ind.is_feasible, ind.fitness, -ind.objective_value),
        reverse=True,
    )

    elites: List[ScheduleChromosome] = []
    seen_sigs: Set[Tuple[Tuple[str, ...], Tuple[Tuple[str, str], ...]]] = set()

    for ind in ranked:
        sig = ind.chromosome.canonical_signature()
        if deduplicate and sig in seen_sigs:
            continue
        seen_sigs.add(sig)
        elites.append(ind.chromosome.copy())
        if len(elites) >= elite_count:
            break

    # Backfill if unique chromosomes were fewer than elite_count
    if len(elites) < elite_count:
        for ind in ranked:
            if len(elites) >= elite_count:
                break
            elites.append(ind.chromosome.copy())

    return elites
