"""Evolutionary and greedy subset optimizer reused by both Selective and Full Reschedulers."""

from dataclasses import dataclass
import random
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.rescheduling.affected_operation_selector import OperationClassificationResult
from src.rescheduling.rescheduling_config import ReschedulingConfig
from src.rescheduling.schedule_repair import (
    _topological_sort_subset,
    decode_repaired_schedule,
    validate_rescheduled_solution,
)
from src.scheduling.metrics import ScheduleMetrics
from src.scheduling.schedule_builder import BuiltSchedule, ScheduledOperation


@dataclass
class RepairOptimizationOutcome:
    """Result from optimizing a target subset of movable/repairable operations."""

    best_schedule: BuiltSchedule
    best_metrics: ScheduleMetrics
    reassignment_reasons: Dict[str, str]
    candidate_evaluations: int
    best_fitness: float
    generations_run: int


def _fitness_score(
    built: BuiltSchedule,
    metrics: ScheduleMetrics,
    baseline_by_op: Dict[str, ScheduledOperation],
    subset_ops: Sequence[str],
    change_penalty_weight: float,
) -> float:
    """Lower is better: primary makespan + tardiness, tiny tie-breaker on shift/reassignment."""
    by_op = {op.operation_id: op for op in built.operations}
    changed_count = 0
    total_abs_shift = 0.0
    for op_id in subset_ops:
        b = baseline_by_op[op_id]
        a = by_op[op_id]
        if a.machine_id != b.machine_id or abs(a.start_time - b.start_time) > 1e-3 or abs(a.end_time - b.end_time) > 1e-3:
            changed_count += 1
        total_abs_shift += abs(a.start_time - b.start_time)

    # Primary objective: recovery Makespan + 2.0 * Total Tardiness
    # Gentle stability tie-breaker only scales down to sub-minute discrimination when requested
    return round(
        float(metrics.makespan)
        + 2.0 * float(metrics.total_tardiness)
        + float(change_penalty_weight) * float(changed_count)
        + 0.002 * float(total_abs_shift),
        6,
    )


def _seed_orders(
    subset_ops: Sequence[str],
    classification: OperationClassificationResult,
    ctx: Dict[str, Any],
) -> List[List[str]]:
    """Build deterministic domain heuristics (planned order, EDD, SPT, priority) repaired to DAG order."""
    pm = ctx["precedence_manager"]
    orders = ctx["orders"]

    planned_seq = sorted(
        subset_ops,
        key=lambda o: (classification.by_operation[o].planned_start, classification.by_operation[o].planned_end, o),
    )
    edd_seq = sorted(
        subset_ops,
        key=lambda o: (
            float(orders[classification.by_operation[o].order_id]["due_time"]),
            classification.by_operation[o].planned_start,
            o,
        ),
    )
    spt_seq = sorted(
        subset_ops,
        key=lambda o: (classification.by_operation[o].remaining_work_if_same_machine, classification.by_operation[o].planned_start, o),
    )
    prio_seq = sorted(
        subset_ops,
        key=lambda o: (
            -int(orders[classification.by_operation[o].order_id]["priority"]),
            float(orders[classification.by_operation[o].order_id]["due_time"]),
            o,
        ),
    )

    unique_seqs: List[List[str]] = []
    seen = set()
    for raw in (planned_seq, edd_seq, spt_seq, prio_seq):
        repaired = _topological_sort_subset(raw, raw, pm)
        key = tuple(repaired)
        if key not in seen:
            seen.add(key)
            unique_seqs.append(repaired)
    return unique_seqs


def _ox_crossover_subset(
    p1: Sequence[str],
    p2: Sequence[str],
    rng: random.Random,
    pm: Any,
) -> List[str]:
    """Order crossover over subset operations followed by precedence topological repair."""
    n = len(p1)
    if n < 3:
        return list(p1)
    a, b = sorted(rng.sample(range(n), 2))
    child: List[Optional[str]] = [None] * n
    child[a : b + 1] = p1[a : b + 1]
    used = set(p1[a : b + 1])
    fill = [gene for gene in p2 if gene not in used]
    idx = 0
    for i in range(n):
        if child[i] is None:
            child[i] = fill[idx]
            idx += 1
    raw = [g for g in child if g is not None]
    return _topological_sort_subset(raw, raw, pm)


def optimize_operation_subset(
    schedule_id: str,
    scenario_id: str,
    algorithm_name: str,
    subset_ops: Sequence[str],
    fixed_ops: Dict[str, ScheduledOperation],
    frozen_ops_for_validation: Optional[Dict[str, ScheduledOperation]],
    immutable_ops: Dict[str, ScheduledOperation],
    classification: OperationClassificationResult,
    baseline_by_op: Dict[str, ScheduledOperation],
    machine_outages: Dict[str, List[Tuple[float, float, str]]],
    ctx: Dict[str, Any],
    config: ReschedulingConfig,
    change_penalty_weight: float = 0.0,
) -> RepairOptimizationOutcome:
    """Optimize operation sequence and compatible machine overrides for a target subset."""
    pm = ctx["precedence_manager"]
    compat_sets = ctx["compat_machine_sets"]
    target_ops = sorted(set(subset_ops))

    if not target_ops:
        built, reasons = decode_repaired_schedule(
            schedule_id=schedule_id,
            scenario_id=scenario_id,
            algorithm_name=algorithm_name,
            repair_sequence=[],
            machine_overrides={},
            fixed_ops=fixed_ops,
            classification=classification,
            machine_outages=machine_outages,
            ctx=ctx,
            allow_machine_reassignment=config.allow_machine_reassignment,
        )
        val, metrics = validate_rescheduled_solution(
            built=built,
            ctx=ctx,
            machine_outages=machine_outages,
            immutable_ops=immutable_ops,
            frozen_ops=frozen_ops_for_validation,
            rescheduling_time=classification.rescheduling_time,
            interruption_policy=classification.interruption_policy,
        )
        if not val.is_feasible:
            raise RuntimeError(f"Empty repair set schedule infeasible: {val.errors}")
        return RepairOptimizationOutcome(
            best_schedule=built,
            best_metrics=metrics,
            reassignment_reasons=reasons,
            candidate_evaluations=1,
            best_fitness=_fitness_score(built, metrics, baseline_by_op, target_ops, change_penalty_weight),
            generations_run=0,
        )

    rng = random.Random(config.random_seed)
    default_machines = {
        op_id: classification.by_operation[op_id].planned_machine_id for op_id in target_ops
    }
    seed_seqs = _seed_orders(target_ops, classification, ctx)

    # Candidate representation: (sequence: List[str], machine_overrides: Optional[Dict[str, str]])
    # Note: None machine_overrides triggers greedy earliest-completion machine reassignment during decode!
    population: List[Tuple[List[str], Optional[Dict[str, str]]]] = []
    for seq in seed_seqs:
        population.append((seq, None))
        population.append((seq, dict(default_machines)))

    def _random_machine_map() -> Optional[Dict[str, str]]:
        if not config.allow_machine_reassignment:
            return dict(default_machines)
        if rng.random() < 0.35:
            return None  # Let greedy compatibility selector pick earliest-completion machine
        m_map: Dict[str, str] = {}
        for op_id in target_ops:
            choices = sorted(compat_sets[op_id])
            m_map[op_id] = rng.choice(choices) if len(choices) > 1 and rng.random() < 0.5 else default_machines[op_id]
        return m_map

    if config.repair_strategy == "greedy_repair":
        eval_candidates = population
        generations_to_run = 0
    else:
        while len(population) < config.population_size:
            base_seq = list(rng.choice(seed_seqs))
            # Perform 1..3 valid swaps followed by topo repair
            for _ in range(rng.randint(1, min(3, max(1, len(base_seq))))):
                if len(base_seq) >= 2:
                    i, j = rng.sample(range(len(base_seq)), 2)
                    base_seq[i], base_seq[j] = base_seq[j], base_seq[i]
            repaired_seq = _topological_sort_subset(base_seq, base_seq, pm)
            population.append((repaired_seq, _random_machine_map()))
        eval_candidates = population[: config.population_size]
        generations_to_run = config.generations

    evaluations = 0
    best_tuple: Optional[Tuple[float, BuiltSchedule, ScheduleMetrics, Dict[str, str]]] = None

    def _evaluate(seq: List[str], m_over: Optional[Dict[str, str]]) -> Tuple[float, BuiltSchedule, ScheduleMetrics, Dict[str, str]]:
        nonlocal evaluations
        evaluations += 1
        built, reasons = decode_repaired_schedule(
            schedule_id=schedule_id,
            scenario_id=scenario_id,
            algorithm_name=algorithm_name,
            repair_sequence=seq,
            machine_overrides=m_over,
            fixed_ops=fixed_ops,
            classification=classification,
            machine_outages=machine_outages,
            ctx=ctx,
            allow_machine_reassignment=config.allow_machine_reassignment,
        )
        val, metrics = validate_rescheduled_solution(
            built=built,
            ctx=ctx,
            machine_outages=machine_outages,
            immutable_ops=immutable_ops,
            frozen_ops=frozen_ops_for_validation,
            rescheduling_time=classification.rescheduling_time,
            interruption_policy=classification.interruption_policy,
        )
        if not val.is_feasible:
            fit = 1e9 + float(len(val.errors)) * 100.0 + float(metrics.makespan)
        else:
            fit = _fitness_score(built, metrics, baseline_by_op, target_ops, change_penalty_weight)
        return (fit, built, metrics, reasons)

    scored_pop = []
    for seq, m_over in eval_candidates:
        res = _evaluate(seq, m_over)
        scored_pop.append((res[0], seq, m_over, res[1], res[2], res[3]))
        if best_tuple is None or res[0] < best_tuple[0]:
            best_tuple = res

    for _gen in range(generations_to_run):
        scored_pop.sort(key=lambda item: item[0])
        next_pop: List[Tuple[List[str], Optional[Dict[str, str]]]] = [
            (list(item[1]), dict(item[2]) if item[2] is not None else None)
            for item in scored_pop[: min(config.elite_count, len(scored_pop))]
        ]

        def _tournament() -> Tuple[List[str], Optional[Dict[str, str]]]:
            contenders = rng.sample(scored_pop, min(config.tournament_size, len(scored_pop)))
            winner = min(contenders, key=lambda x: x[0])
            return list(winner[1]), (dict(winner[2]) if winner[2] is not None else None)

        while len(next_pop) < config.population_size:
            p1_seq, p1_m = _tournament()
            p2_seq, p2_m = _tournament()

            if config.allow_sequence_adjustment and rng.random() < config.crossover_probability:
                c_seq = _ox_crossover_subset(p1_seq, p2_seq, rng, pm)
            else:
                c_seq = list(p1_seq)

            if not config.allow_machine_reassignment:
                c_m: Optional[Dict[str, str]] = dict(default_machines)
            elif rng.random() < 0.25:
                c_m = None  # Greedy machine slot selection
            else:
                base_m1 = p1_m if p1_m is not None else default_machines
                base_m2 = p2_m if p2_m is not None else default_machines
                c_m = {
                    op_id: (base_m1[op_id] if rng.random() < 0.5 else base_m2[op_id])
                    for op_id in target_ops
                }

            # Mutation
            if config.allow_sequence_adjustment and rng.random() < config.mutation_probability and len(c_seq) >= 2:
                i, j = rng.sample(range(len(c_seq)), 2)
                c_seq[i], c_seq[j] = c_seq[j], c_seq[i]
                c_seq = _topological_sort_subset(c_seq, c_seq, pm)

            if config.allow_machine_reassignment and c_m is not None and rng.random() < config.mutation_probability:
                mut_op = rng.choice(target_ops)
                choices = sorted(compat_sets[mut_op])
                if len(choices) > 1:
                    c_m[mut_op] = rng.choice(choices)

            next_pop.append((c_seq, c_m))

        scored_pop = []
        for seq, m_over in next_pop:
            res = _evaluate(seq, m_over)
            scored_pop.append((res[0], seq, m_over, res[1], res[2], res[3]))
            if best_tuple is None or res[0] < best_tuple[0]:
                best_tuple = res

    assert best_tuple is not None
    return RepairOptimizationOutcome(
        best_schedule=best_tuple[1],
        best_metrics=best_tuple[2],
        reassignment_reasons=best_tuple[3],
        candidate_evaluations=evaluations,
        best_fitness=best_tuple[0],
        generations_run=generations_to_run,
    )
