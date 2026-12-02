"""Independent 4-objective evaluator for decoded FJSP schedules (Makespan, Tardiness, Cost, Energy)."""

from collections import defaultdict
from dataclasses import dataclass, field
import math
from typing import Any, Dict, Tuple

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.decoding import decode_chromosome
from src.scheduling.metrics import ScheduleMetrics, compute_schedule_metrics
from src.scheduling.schedule_builder import BuiltSchedule
from src.scheduling.schedule_validator import ScheduleValidationReport, validate_schedule


@dataclass
class NSGA2Individual:
    """Stores a chromosome, its decoded schedule, independent 4D objectives, rank, & crowding distance."""

    chromosome: ScheduleChromosome
    built_schedule: BuiltSchedule
    validation_report: ScheduleValidationReport
    metrics: ScheduleMetrics
    objectives: Tuple[float, float, float, float]  # (makespan_min, tardiness_min, cost_inr, energy_kwh)
    is_feasible: bool
    rank: int = 10**9
    crowding_distance: float = 0.0
    extra_info: Dict[str, Any] = field(default_factory=dict)


def compute_independent_objectives(
    built: BuiltSchedule,
    machines: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
) -> Tuple[float, float, float, float]:
    """Compute [makespan (min), total_tardiness (min), total_cost (INR), total_energy (kWh)] independently.

    Definitions match Phase 7/8/11 consistently:
    - Makespan: max(op.end_time) across all scheduled operations.
    - Total Tardiness: sum_o max(0, completion_time_o - due_time_o) across all orders.
    - Total Cost: sum_op (machine.hourly_cost * (op.processing_time / 60.0)) without setup double-counting.
    - Total Energy: sum_op (machine.power_kw * (op.processing_time / 60.0)) active processing slot kWh.
    """
    if not built.operations:
        raise ValueError("Cannot compute objectives for an empty schedule.")

    makespan = 0.0
    order_completions: Dict[str, float] = defaultdict(float)
    total_cost = 0.0
    total_energy = 0.0

    for op in built.operations:
        if op.end_time > makespan:
            makespan = float(op.end_time)
        if op.end_time > order_completions[op.order_id]:
            order_completions[op.order_id] = float(op.end_time)

        m_info = machines[op.machine_id]
        hours = float(op.processing_time) / 60.0
        total_cost += float(m_info["hourly_cost"]) * hours
        total_energy += float(m_info["power_kw"]) * hours

    total_tardiness = 0.0
    for order_id, order in orders.items():
        comp = order_completions.get(order_id, 0.0)
        due = float(order["due_time"])
        total_tardiness += max(0.0, comp - due)

    vec = (
        round(makespan, 4),
        round(total_tardiness, 4),
        round(total_cost, 4),
        round(total_energy, 5),
    )

    for idx, val in enumerate(vec):
        if math.isnan(val) or math.isinf(val) or val < 0.0:
            raise ValueError(f"Invalid objective component at index {idx}: {val!r}")

    return vec


def evaluate_nsga2_individual(
    chromosome: ScheduleChromosome,
    ctx: Dict[str, Any],
    scenario_id: str = "SC001",
    schedule_id: str = "SCH_NSGA2",
) -> NSGA2Individual:
    """Decode chromosome, independently validate feasibility, and compute 4 minimization objectives."""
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
        algorithm="NSGA-II",
    )
    val_report = validate_schedule(
        schedule_id=built.schedule_id,
        algorithm=built.algorithm,
        scheduled_operations=built.operations,
        machines=ctx["machines"],
        orders=ctx["orders"],
        operations=ctx["operations"],
        precedence_edges=ctx["precedence_edges"],
        compatibility_map=ctx["compat_machine_sets"],
    )
    metrics = compute_schedule_metrics(
        built=built,
        validation_report=val_report,
        machines=ctx["machines"],
        orders=ctx["orders"],
    )
    objectives = compute_independent_objectives(
        built=built,
        machines=ctx["machines"],
        orders=ctx["orders"],
    )
    return NSGA2Individual(
        chromosome=chromosome,
        built_schedule=built,
        validation_report=val_report,
        metrics=metrics,
        objectives=objectives,
        is_feasible=bool(val_report.is_feasible),
    )
