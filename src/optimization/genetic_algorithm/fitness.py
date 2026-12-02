"""Feasibility-first fitness evaluation for Genetic Algorithm schedules."""

from dataclasses import dataclass
from typing import Any, Dict

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.decoding import decode_chromosome
from src.optimization.schedule_evaluator import evaluate_built_schedule
from src.scheduling.metrics import ScheduleMetrics
from src.scheduling.schedule_builder import BuiltSchedule
from src.scheduling.schedule_validator import ScheduleValidationReport


@dataclass
class EvaluatedIndividual:
    """Container pairing a chromosome with decoded schedule, feasibility, KPIs, and scalar fitness."""

    chromosome: ScheduleChromosome
    built_schedule: BuiltSchedule
    validation_report: ScheduleValidationReport
    metrics: ScheduleMetrics
    objective_name: str
    objective_value: float
    fitness: float
    is_feasible: bool


def evaluate_chromosome_fitness(
    chromosome: ScheduleChromosome,
    ctx: Dict[str, Any],
    objective_name: str = "makespan",
    scenario_id: str = "SC001",
    schedule_id: str = "SCH_GA",
) -> EvaluatedIndividual:
    """Decode chromosome, validate independently, and compute deterministic maximization fitness."""
    try:
        built = decode_chromosome(
            chromosome=chromosome,
            machines=ctx["machines"],
            orders=ctx["orders"],
            operations=ctx["operations"],
            precedence_manager=ctx["precedence_manager"],
            compatibility_map=ctx["compat_machine_sets"],
            estimator=ctx["estimator"],
            schedule_id=schedule_id,
            scenario_id=scenario_id,
        )
        val_report, metrics = evaluate_built_schedule(built, ctx)
        is_feasible = bool(val_report.is_feasible)
    except Exception as exc:
        # Treat undecodable/invalid chromosomes strictly worse than any feasible schedule
        raise ValueError(f"Failed to decode chromosome: {exc}") from exc

    if objective_name == "makespan":
        obj_val = float(metrics.makespan)
    elif objective_name == "total_tardiness":
        obj_val = float(metrics.total_tardiness)
    elif objective_name == "total_cost":
        obj_val = float(metrics.total_cost)
    elif objective_name == "total_energy":
        obj_val = float(metrics.total_energy)
    else:
        raise ValueError(f"Unsupported objective_name: {objective_name!r}")

    # Feasibility-first fitness: feasible schedules always lie in (0, 1], infeasible get negative fitness
    if is_feasible:
        fitness = round(1.0 / (1.0 + max(0.0, obj_val)), 8)
    else:
        fitness = -1000.0 - float(len(val_report.errors)) - obj_val

    return EvaluatedIndividual(
        chromosome=chromosome,
        built_schedule=built,
        validation_report=val_report,
        metrics=metrics,
        objective_name=objective_name,
        objective_value=obj_val,
        fitness=fitness,
        is_feasible=is_feasible,
    )
