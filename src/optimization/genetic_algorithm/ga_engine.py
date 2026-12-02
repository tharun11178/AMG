"""Main Genetic Algorithm Optimization Engine (Phase 11) with full tracking & verification."""

from dataclasses import dataclass
import random
import time
from typing import Any, Dict, List, Optional

from src.optimization.genetic_algorithm.crossover import crossover_chromosomes
from src.optimization.genetic_algorithm.elitism import preserve_elites
from src.optimization.genetic_algorithm.fitness import EvaluatedIndividual, evaluate_chromosome_fitness
from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.genetic_algorithm.mutation import mutate_chromosome
from src.optimization.genetic_algorithm.population import generate_initial_population
from src.optimization.genetic_algorithm.selection import tournament_selection
from src.optimization.genetic_algorithm.termination import TerminationChecker
from src.optimization.schedule_evaluator import load_optimization_context
from src.scheduling.schedule_validator import validate_schedule


@dataclass
class GARunResult:
    """Complete reproducible output of a single Genetic Algorithm run."""

    config: GAConfig
    best_individual: EvaluatedIndividual
    generation_history: List[Dict[str, Any]]
    termination_reason: str
    total_generations_run: int
    total_runtime_seconds: float
    total_repairs_recorded: int
    estimation_source_summary: str


class GeneticAlgorithmEngine:
    """Single-objective FJSP Genetic Algorithm minimizing configurable makespan (or alternative KPI)."""

    def __init__(self, config: GAConfig, context: Optional[Dict[str, Any]] = None) -> None:
        self.config = config
        self.ctx = context if context is not None else load_optimization_context(config)

    def run(self, schedule_id: str = "SCH_GA_BEST") -> GARunResult:
        t0 = time.perf_counter()
        rng = random.Random(self.config.random_seed)
        op_set = set(self.ctx["operations"].keys())
        compat_sets = self.ctx["compat_machine_sets"]
        prec_mgr = self.ctx["precedence_manager"]

        population = generate_initial_population(self.config, self.ctx, rng)
        termination = TerminationChecker(
            max_generations=self.config.generations,
            max_runtime_seconds=self.config.max_runtime_seconds,
            no_improvement_patience=self.config.no_improvement_patience,
            convergence_tolerance=self.config.convergence_tolerance,
        )

        best_ever: Optional[EvaluatedIndividual] = None
        prev_best_makespan: Optional[float] = None
        history: List[Dict[str, Any]] = []
        total_repairs = sum(ch.repair_count for ch in population)
        term_reason = "max_generations_reached"
        gens_executed = 0

        for gen in range(1, self.config.generations + 1):
            evaluated: List[EvaluatedIndividual] = [
                evaluate_chromosome_fitness(
                    chromosome=ch,
                    ctx=self.ctx,
                    objective_name=self.config.objective,
                    scenario_id=self.config.scenario_id,
                    schedule_id=f"{schedule_id}_G{gen}",
                )
                for ch in population
            ]

            gen_best = max(evaluated, key=lambda ind: (ind.is_feasible, ind.fitness, -ind.objective_value))
            if best_ever is None or (
                (gen_best.is_feasible, gen_best.fitness, -gen_best.objective_value)
                > (best_ever.is_feasible, best_ever.fitness, -best_ever.objective_value)
            ):
                best_ever = gen_best

            feasible_inds = [ind for ind in evaluated if ind.is_feasible]
            makespans = [ind.metrics.makespan for ind in evaluated]
            fitnesses = [ind.fitness for ind in evaluated]
            unique_sigs = len({ch.canonical_signature() for ch in population})
            curr_best_ms = best_ever.metrics.makespan
            improvement = (
                round(prev_best_makespan - curr_best_ms, 4) if prev_best_makespan is not None else 0.0
            )
            prev_best_makespan = curr_best_ms

            history.append(
                {
                    "random_seed": self.config.random_seed,
                    "generation": gen,
                    "best_fitness": round(best_ever.fitness, 8),
                    "gen_best_fitness": round(gen_best.fitness, 8),
                    "best_objective": round(best_ever.objective_value, 4),
                    "best_makespan": best_ever.metrics.makespan,
                    "gen_best_makespan": gen_best.metrics.makespan,
                    "avg_fitness": round(sum(fitnesses) / len(fitnesses), 8),
                    "avg_makespan": round(sum(makespans) / len(makespans), 4),
                    "worst_makespan": round(max(makespans), 4),
                    "feasible_count": len(feasible_inds),
                    "population_size": len(evaluated),
                    "unique_chromosomes": unique_sigs,
                    "improvement_from_prev_gen": improvement,
                }
            )

            gens_executed = gen
            termination.update_best(best_ever.objective_value)
            should_stop, term_reason = termination.should_stop(gen)
            if should_stop:
                break

            # Produce next generation: Elitism -> Tournament Selection -> POX Crossover -> Mutation
            next_population = preserve_elites(evaluated, self.config.elite_count, deduplicate=True)
            while len(next_population) < self.config.population_size:
                p1 = tournament_selection(evaluated, self.config.tournament_size, rng)
                p2 = tournament_selection(evaluated, self.config.tournament_size, rng)
                c1, c2 = crossover_chromosomes(
                    parent1=p1,
                    parent2=p2,
                    operations=self.ctx["operations"],
                    compatibility_map=compat_sets,
                    precedence_manager=prec_mgr,
                    rng=rng,
                    crossover_probability=self.config.crossover_probability,
                )
                c1_mut = mutate_chromosome(
                    c1, op_set, compat_sets, prec_mgr, rng, self.config.mutation_probability
                )
                total_repairs += c1_mut.repair_count
                next_population.append(c1_mut)

                if len(next_population) < self.config.population_size:
                    c2_mut = mutate_chromosome(
                        c2, op_set, compat_sets, prec_mgr, rng, self.config.mutation_probability
                    )
                    total_repairs += c2_mut.repair_count
                    next_population.append(c2_mut)

            population = next_population

        assert best_ever is not None

        # Independent Phase 7 schedule validator verification on final winner
        final_eval = evaluate_chromosome_fitness(
            chromosome=best_ever.chromosome,
            ctx=self.ctx,
            objective_name=self.config.objective,
            scenario_id=self.config.scenario_id,
            schedule_id=schedule_id,
        )
        independent_val = validate_schedule(
            schedule_id=final_eval.built_schedule.schedule_id,
            algorithm="GENETIC_ALGORITHM",
            scheduled_operations=final_eval.built_schedule.operations,
            machines=self.ctx["machines"],
            orders=self.ctx["orders"],
            operations=self.ctx["operations"],
            precedence_edges=self.ctx["precedence_edges"],
            compatibility_map=compat_sets,
        )
        if not independent_val.is_feasible:
            raise RuntimeError(
                f"GA produced infeasible final schedule according to independent validator: {independent_val.errors}"
            )

        total_runtime = round(time.perf_counter() - t0, 4)
        return GARunResult(
            config=self.config,
            best_individual=final_eval,
            generation_history=history,
            termination_reason=term_reason,
            total_generations_run=gens_executed,
            total_runtime_seconds=total_runtime,
            total_repairs_recorded=total_repairs,
            estimation_source_summary=self.ctx["estimator"].active_source_summary,
        )
