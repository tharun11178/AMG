"""Main NSGA-II Multi-Objective Evolutionary Optimization Engine (Deb et al. 2002)."""

from dataclasses import dataclass
import random
import time
from typing import Any, Dict, List, Optional, Tuple

from src.optimization.genetic_algorithm.crossover import crossover_chromosomes
from src.optimization.genetic_algorithm.mutation import mutate_chromosome
from src.optimization.genetic_algorithm.termination import TerminationChecker
from src.optimization.multi_objective_metrics import compute_normalized_hypervolume_4d
from src.optimization.nsga2.crowding_distance import compute_crowding_distances
from src.optimization.nsga2.non_dominated_sorting import fast_non_dominated_sort
from src.optimization.nsga2.nsga2_config import NSGA2Config
from src.optimization.nsga2.objective_evaluator import NSGA2Individual, evaluate_nsga2_individual
from src.optimization.nsga2.pareto_extractor import ParetoSolution, extract_pareto_front
from src.optimization.nsga2.population import generate_nsga2_initial_population
from src.optimization.nsga2.selection import nsga2_tournament_selection
from src.optimization.schedule_evaluator import load_optimization_context
from src.scheduling.schedule_validator import validate_schedule


@dataclass
class NSGA2RunResult:
    """Complete reproducible result of one NSGA-II multi-objective run."""

    config: NSGA2Config
    final_population: List[NSGA2Individual]
    pareto_solutions: List[ParetoSolution]
    generation_history: List[Dict[str, Any]]
    termination_reason: str
    total_generations_run: int
    total_runtime_seconds: float
    infeasible_candidates_seen: int
    total_repairs_recorded: int
    estimation_source_summary: str
    hv_reference_bounds: Tuple[Tuple[float, float, float, float], Tuple[float, float, float, float]]


def _assign_ranks_and_crowding(population: List[NSGA2Individual]) -> List[List[int]]:
    """Assign non-domination ranks and per-front crowding distances in-place."""
    if not population:
        return []
    objs = [ind.objectives for ind in population]
    feas = [ind.is_feasible for ind in population]
    fronts, ranks = fast_non_dominated_sort(objs, feas)
    for idx, r in enumerate(ranks):
        population[idx].rank = r

    for front in fronts:
        dists = compute_crowding_distances(front, objs)
        for idx, d in dists.items():
            population[idx].crowding_distance = d
    return fronts


def _environmental_selection(
    combined: List[NSGA2Individual],
    target_size: int,
) -> List[NSGA2Individual]:
    """Select exact target_size survivors from R = P + Q via rank ascending, then crowding descending."""
    fronts = _assign_ranks_and_crowding(combined)
    next_pop: List[NSGA2Individual] = []
    for front in fronts:
        if len(next_pop) + len(front) <= target_size:
            for idx in front:
                next_pop.append(combined[idx])
        else:
            remaining = target_size - len(next_pop)
            sorted_front = sorted(
                front,
                key=lambda idx: (-combined[idx].crowding_distance, combined[idx].objectives),
            )
            for idx in sorted_front[:remaining]:
                next_pop.append(combined[idx])
            break
    return next_pop


class NSGA2Engine:
    """NSGA-II engine simultaneously minimizing Makespan, Tardiness, Cost, & Energy."""

    def __init__(
        self,
        config: NSGA2Config,
        context: Optional[Dict[str, Any]] = None,
        hv_bounds: Optional[Tuple[Tuple[float, float, float, float], Tuple[float, float, float, float]]] = None,
    ) -> None:
        self.config = config
        self.ctx = context if context is not None else load_optimization_context(config)
        self.hv_bounds = hv_bounds

    def _compute_initial_hv_bounds(
        self, initial_pop: List[NSGA2Individual]
    ) -> Tuple[Tuple[float, float, float, float], Tuple[float, float, float, float]]:
        if self.hv_bounds is not None:
            return self.hv_bounds
        objs = [ind.objectives for ind in initial_pop]
        ideal = tuple(min(o[m] for o in objs) * 0.85 for m in range(4))
        nadir = tuple(max(1.0, max(o[m] for o in objs) * 1.10) for m in range(4))
        return (ideal, nadir)  # type: ignore[return-value]

    def run(self) -> NSGA2RunResult:
        t0 = time.perf_counter()
        rng = random.Random(self.config.random_seed)
        op_set = set(self.ctx["operations"].keys())
        compat_sets = self.ctx["compat_machine_sets"]
        prec_mgr = self.ctx["precedence_manager"]
        exp_id = self.config.resolved_experiment_id

        init_chroms = generate_nsga2_initial_population(self.config, self.ctx, rng)
        population: List[NSGA2Individual] = [
            evaluate_nsga2_individual(
                ch,
                self.ctx,
                scenario_id=self.config.scenario_id,
                schedule_id=f"{exp_id}_G0_I{idx}",
            )
            for idx, ch in enumerate(init_chroms)
        ]

        hv_bounds = self._compute_initial_hv_bounds(population)
        infeasible_seen = sum(1 for ind in population if not ind.is_feasible)
        total_repairs = sum(ch.repair_count for ch in init_chroms)

        fronts = _assign_ranks_and_crowding(population)
        termination = TerminationChecker(
            max_generations=self.config.generations,
            max_runtime_seconds=self.config.max_runtime_seconds,
        )

        history: List[Dict[str, Any]] = []
        term_reason = "max_generations_reached"
        gens_run = 0

        for gen in range(1, self.config.generations + 1):
            # Build offspring Q using crowded-comparison tournament, POX/uniform crossover, & mutation
            offspring_chroms = []
            while len(offspring_chroms) < self.config.population_size:
                p1 = nsga2_tournament_selection(population, self.config.tournament_size, rng)
                p2 = nsga2_tournament_selection(population, self.config.tournament_size, rng)
                c1, c2 = crossover_chromosomes(
                    parent1=p1,
                    parent2=p2,
                    operations=self.ctx["operations"],
                    compatibility_map=compat_sets,
                    precedence_manager=prec_mgr,
                    rng=rng,
                    crossover_probability=self.config.crossover_probability,
                )
                m1 = mutate_chromosome(
                    c1, op_set, compat_sets, prec_mgr, rng, self.config.mutation_probability
                )
                total_repairs += m1.repair_count
                offspring_chroms.append(m1)

                if len(offspring_chroms) < self.config.population_size:
                    m2 = mutate_chromosome(
                        c2, op_set, compat_sets, prec_mgr, rng, self.config.mutation_probability
                    )
                    total_repairs += m2.repair_count
                    offspring_chroms.append(m2)

            offspring: List[NSGA2Individual] = [
                evaluate_nsga2_individual(
                    ch,
                    self.ctx,
                    scenario_id=self.config.scenario_id,
                    schedule_id=f"{exp_id}_G{gen}_O{idx}",
                )
                for idx, ch in enumerate(offspring_chroms)
            ]
            infeasible_seen += sum(1 for ind in offspring if not ind.is_feasible)

            # Combine parent + offspring -> environmental selection to exact population_size
            combined = population + offspring
            population = _environmental_selection(combined, self.config.population_size)
            fronts = _assign_ranks_and_crowding(population)

            rank1_inds = [population[i] for i in fronts[0]] if fronts else []
            feasible_count = sum(1 for ind in population if ind.is_feasible)
            front1_objs = [ind.objectives for ind in rank1_inds if ind.is_feasible]
            hv = compute_normalized_hypervolume_4d(front1_objs, hv_bounds[0], hv_bounds[1])

            history.append(
                {
                    "experiment_id": exp_id,
                    "random_seed": self.config.random_seed,
                    "generation": gen,
                    "pareto_front_size": len(rank1_inds),
                    "feasible_count": feasible_count,
                    "population_size": len(population),
                    "min_makespan": round(min(o[0] for o in front1_objs), 2) if front1_objs else None,
                    "min_tardiness": round(min(o[1] for o in front1_objs), 2) if front1_objs else None,
                    "min_cost": round(min(o[2] for o in front1_objs), 2) if front1_objs else None,
                    "min_energy": round(min(o[3] for o in front1_objs), 3) if front1_objs else None,
                    "hypervolume_norm": hv,
                }
            )

            gens_run = gen
            should_stop, term_reason = termination.should_stop(gen)
            if should_stop:
                break

        pareto_solutions = extract_pareto_front(population, experiment_id=exp_id, deduplicate_by_objectives=True)

        # Independent Phase 7 validation on every final Pareto schedule
        for sol in pareto_solutions:
            ind_val = validate_schedule(
                schedule_id=sol.solution_id,
                algorithm="NSGA-II",
                scheduled_operations=sol.individual.built_schedule.operations,
                machines=self.ctx["machines"],
                orders=self.ctx["orders"],
                operations=self.ctx["operations"],
                precedence_edges=self.ctx["precedence_edges"],
                compatibility_map=compat_sets,
            )
            if not ind_val.is_feasible:
                raise RuntimeError(
                    f"Extracted Pareto solution {sol.solution_id} failed independent validation: {ind_val.errors}"
                )

        runtime_sec = round(time.perf_counter() - t0, 4)
        return NSGA2RunResult(
            config=self.config,
            final_population=population,
            pareto_solutions=pareto_solutions,
            generation_history=history,
            termination_reason=term_reason,
            total_generations_run=gens_run,
            total_runtime_seconds=runtime_sec,
            infeasible_candidates_seen=infeasible_seen,
            total_repairs_recorded=total_repairs,
            estimation_source_summary=self.ctx["estimator"].active_source_summary,
            hv_reference_bounds=hv_bounds,
        )
