"""Diverse initial population generation combining Phase 7 heuristics & random topological chromosomes."""

import random
from typing import Any, Dict, List

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.encoding import (
    create_random_valid_chromosome,
    encode_schedule_to_chromosome,
)
from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.genetic_algorithm.repair import repair_chromosome
from src.scheduling.schedule_builder import build_schedule
from src.scheduling.scheduling_config import SUPPORTED_ALGORITHMS


def generate_initial_population(
    config: GAConfig,
    ctx: Dict[str, Any],
    rng: random.Random,
) -> List[ScheduleChromosome]:
    """Create initial valid chromosome population with baseline seeds + randomized diversity."""
    op_ids = set(ctx["operations"].keys())
    compat_sets = ctx["compat_machine_sets"]
    prec_mgr = ctx["precedence_manager"]

    population: List[ScheduleChromosome] = []

    if config.seed_with_baselines:
        for idx, algo in enumerate(SUPPORTED_ALGORITHMS, start=1):
            if len(population) >= config.population_size:
                break
            built = build_schedule(
                schedule_id=f"SEED_{idx:02d}",
                scenario_id=config.scenario_id,
                algorithm=algo,
                machine_strategy="earliest_completion_time",
                schedule_version=1,
                machines=ctx["machines"],
                orders=ctx["orders"],
                operations=ctx["operations"],
                precedence_manager=prec_mgr,
                compatibility_map=ctx["compat_with_scores"],
                estimator=ctx["estimator"],
            )
            chrom = encode_schedule_to_chromosome(built)
            repaired = repair_chromosome(chrom, op_ids, compat_sets, prec_mgr)
            population.append(repaired)

    while len(population) < config.population_size:
        cand = create_random_valid_chromosome(
            operation_ids=op_ids,
            compatibility_map=compat_sets,
            precedence_manager=prec_mgr,
            rng=rng,
        )
        population.append(cand)

    return population
