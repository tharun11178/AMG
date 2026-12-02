"""NSGA-II Crowded-Comparison Tournament Selection (prefer lower rank, then higher crowding)."""

import random
from typing import List

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.nsga2.objective_evaluator import NSGA2Individual


def crowded_tournament_winner(
    a: NSGA2Individual,
    b: NSGA2Individual,
    rng: random.Random,
) -> NSGA2Individual:
    """Compare two individuals via Deb's crowded-comparison operator."""
    if a.is_feasible != b.is_feasible:
        return a if a.is_feasible else b
    if a.rank != b.rank:
        return a if a.rank < b.rank else b
    if abs(a.crowding_distance - b.crowding_distance) > 1e-12:
        return a if a.crowding_distance > b.crowding_distance else b
    return a if rng.random() < 0.5 else b


def nsga2_tournament_selection(
    population: List[NSGA2Individual],
    tournament_size: int,
    rng: random.Random,
) -> ScheduleChromosome:
    """Select one parent chromosome via crowded-comparison tournament selection."""
    if not population:
        raise ValueError("Cannot select parent from an empty NSGA-II population.")
    k = max(2, min(int(tournament_size), len(population)))
    competitors = rng.sample(population, k)
    best = competitors[0]
    for challenger in competitors[1:]:
        best = crowded_tournament_winner(best, challenger, rng)
    return best.chromosome.copy()
