"""NSGA-II Population Generator extending Phase 11 heuristics + multi-objective extreme seeds."""

import random
from typing import Any, Dict, List

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.encoding import (
    create_random_valid_chromosome,
    encode_schedule_to_chromosome,
    generate_random_topological_sequence,
)
from src.optimization.genetic_algorithm.repair import repair_chromosome
from src.optimization.nsga2.nsga2_config import NSGA2Config
from src.scheduling.schedule_builder import build_schedule
from src.scheduling.scheduling_config import SUPPORTED_ALGORITHMS


def generate_nsga2_initial_population(
    config: NSGA2Config,
    ctx: Dict[str, Any],
    rng: random.Random,
) -> List[ScheduleChromosome]:
    """Build valid diverse population mixing heuristics, low-cost/energy machine seeds, & random individuals."""
    op_ids = set(ctx["operations"].keys())
    compat_sets = ctx["compat_machine_sets"]
    machines = ctx["machines"]
    prec_mgr = ctx["precedence_manager"]

    population: List[ScheduleChromosome] = []

    if config.seed_with_heuristics:
        for idx, algo in enumerate(SUPPORTED_ALGORITHMS, start=1):
            if len(population) >= config.population_size:
                break
            built = build_schedule(
                schedule_id=f"NSGA2_SEED_{idx:02d}",
                scenario_id=config.scenario_id,
                algorithm=algo,
                machine_strategy="earliest_completion_time",
                schedule_version=1,
                machines=machines,
                orders=ctx["orders"],
                operations=ctx["operations"],
                precedence_manager=prec_mgr,
                compatibility_map=ctx["compat_with_scores"],
                estimator=ctx["estimator"],
            )
            chrom = encode_schedule_to_chromosome(built)
            population.append(repair_chromosome(chrom, op_ids, compat_sets, prec_mgr))

        # Add cost-oriented & energy-oriented extreme machine assignment seeds
        if len(population) + 2 <= config.population_size:
            low_cost_machines = {
                op_id: min(
                    sorted(compat_sets[op_id]),
                    key=lambda m: float(machines[m]["hourly_cost"]) * ctx["estimator"].estimate(op_id, m).processing_time,
                )
                for op_id in sorted(op_ids)
            }
            low_energy_machines = {
                op_id: min(
                    sorted(compat_sets[op_id]),
                    key=lambda m: float(machines[m]["power_kw"]) * ctx["estimator"].estimate(op_id, m).processing_time,
                )
                for op_id in sorted(op_ids)
            }
            seq_a = generate_random_topological_sequence(op_ids, prec_mgr, rng)
            seq_b = generate_random_topological_sequence(op_ids, prec_mgr, rng)
            population.append(repair_chromosome(ScheduleChromosome(seq_a, low_cost_machines), op_ids, compat_sets, prec_mgr))
            population.append(repair_chromosome(ScheduleChromosome(seq_b, low_energy_machines), op_ids, compat_sets, prec_mgr))

    while len(population) < config.population_size:
        population.append(
            create_random_valid_chromosome(
                operation_ids=op_ids,
                compatibility_map=compat_sets,
                precedence_manager=prec_mgr,
                rng=rng,
            )
        )

    return population
