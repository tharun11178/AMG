"""Parent selection operators (Tournament Selection) for Phase 11 GA."""

import random
from typing import List

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.fitness import EvaluatedIndividual


def tournament_selection(
    population: List[EvaluatedIndividual],
    tournament_size: int,
    rng: random.Random,
) -> ScheduleChromosome:
    """Select one parent chromosome via deterministic k-way tournament without modifying inputs."""
    if not population:
        raise ValueError("Cannot run tournament selection on an empty population.")
    k = max(1, min(int(tournament_size), len(population)))
    competitors = rng.sample(population, k)
    winner = max(
        competitors,
        key=lambda ind: (ind.is_feasible, ind.fitness, -ind.objective_value),
    )
    return winner.chromosome.copy()
