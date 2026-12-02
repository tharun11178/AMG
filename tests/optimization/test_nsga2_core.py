"""Unit tests for NSGA-II objectives, Pareto dominance, sorting, crowding distance, selection, & HV."""

import math
import random

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.multi_objective_metrics import _hv_recursive, compute_spacing
from src.optimization.nsga2.crowding_distance import compute_crowding_distances
from src.optimization.nsga2.non_dominated_sorting import dominates, fast_non_dominated_sort
from src.optimization.nsga2.objective_evaluator import NSGA2Individual, compute_independent_objectives
from src.optimization.nsga2.selection import crowded_tournament_winner, nsga2_tournament_selection
from src.scheduling.metrics import ScheduleMetrics
from src.scheduling.schedule_builder import BuiltSchedule, ScheduledOperation
from src.scheduling.schedule_validator import ScheduleValidationReport


def test_independent_objective_evaluator_exact_values_and_units() -> None:
    machines = {
        "M1": {"machine_id": "M1", "hourly_cost": 600.0, "power_kw": 6.0},
        "M2": {"machine_id": "M2", "hourly_cost": 300.0, "power_kw": 3.0},
    }
    orders = {
        "O1": {"order_id": "O1", "due_time": 35.0},
        "O2": {"order_id": "O2", "due_time": 20.0},
    }
    ops = [
        ScheduledOperation("S1", "SC001", "O1-01", "O1", "M1", 0.0, 30.0, 30.0, 2.0, "NSGA-II", "PLANNED", "test", False),
        ScheduledOperation("S1", "SC001", "O2-01", "O2", "M2", 0.0, 30.0, 30.0, 2.0, "NSGA-II", "PLANNED", "test", False),
    ]
    built = BuiltSchedule("S1", "SC001", "NSGA-II", "ga", 1, ops, 0.01, 0)
    objs = compute_independent_objectives(built, machines, orders)

    # Makespan = 30.0; Tardiness = max(0, 30-35) + max(0, 30-20) = 10.0;
    # Cost = 600*(0.5) + 300*(0.5) = 450.0 INR; Energy = 6*(0.5) + 3*(0.5) = 4.5 kWh
    assert objs == (30.0, 10.0, 450.0, 4.5)
    assert all(not math.isnan(v) and v >= 0.0 for v in objs)


def test_dominance_and_fast_non_dominated_sorting_manual_fronts() -> None:
    assert dominates((1.0, 5.0, 10.0), (2.0, 5.0, 10.0)) is True
    assert dominates((1.0, 5.0, 10.0), (1.0, 5.0, 10.0)) is False
    assert dominates((1.0, 6.0), (2.0, 4.0)) is False
    assert dominates((100.0, 100.0), (1.0, 1.0), feasible_a=True, feasible_b=False) is True

    # Known manual multi-front vectors:
    # 0: (1, 5) Front 1
    # 1: (3, 2) Front 1
    # 2: (3, 2) Front 1 (equal non-dominated copy)
    # 3: (2, 6) Front 2 (dominated by 0)
    # 4: (4, 3) Front 2 (dominated by 1 & 2)
    # 5: (5, 7) Front 3 (dominated by all)
    # 6: (0, 0) infeasible -> last front!
    pts = [(1.0, 5.0), (3.0, 2.0), (3.0, 2.0), (2.0, 6.0), (4.0, 3.0), (5.0, 7.0), (0.0, 0.0)]
    feas = [True, True, True, True, True, True, False]
    fronts, ranks = fast_non_dominated_sort(pts, feas)

    assert sorted(fronts[0]) == [0, 1, 2]
    assert sorted(fronts[1]) == [3, 4]
    assert sorted(fronts[2]) == [5]
    assert sorted(fronts[3]) == [6]
    assert ranks[6] == 4

    assert fast_non_dominated_sort([]) == ([], [])


def test_crowding_distance_boundaries_interior_ties_and_zero_range() -> None:
    # Small front <= 2
    assert compute_crowding_distances([0, 1], [(1.0, 2.0), (2.0, 1.0)]) == {0: float("inf"), 1: float("inf")}

    # 3-point manual front with zero range on objective 1 (tardiness = 0 for all)
    objs = [(10.0, 0.0, 100.0), (15.0, 0.0, 80.0), (30.0, 0.0, 60.0)]
    dists = compute_crowding_distances([0, 1, 2], objs)
    assert math.isinf(dists[0]) and math.isinf(dists[2])
    # Point 1 interior: obj0 -> (30-10)/(30-10)=1.0, obj1 -> 0.0 (zero span guard!), obj2 -> (100-60)/(100-60)=1.0 => 2.0
    assert abs(dists[1] - 2.0) < 1e-9


def test_crowded_selection_and_exact_hypervolume_and_spacing() -> None:
    rng = random.Random(42)
    dummy_b = BuiltSchedule("S", "SC", "NSGA-II", "ga", 1, [], 0.0, 0)
    dummy_v = ScheduleValidationReport("S", "NSGA-II", True)
    dummy_m = ScheduleMetrics("S", "SC", "NSGA-II", "ga", True, 10.0, 10.0, 0.0, 0, 1, 50.0, 5.0, 10.0, 1.0, 0.0, 0, {}, {})

    a = NSGA2Individual(ScheduleChromosome(["A"], {"A": "M1"}), dummy_b, dummy_v, dummy_m, (10.0, 0.0, 50.0, 1.0), True, rank=1, crowding_distance=0.5)
    b = NSGA2Individual(ScheduleChromosome(["B"], {"B": "M1"}), dummy_b, dummy_v, dummy_m, (12.0, 0.0, 45.0, 1.2), True, rank=2, crowding_distance=9.0)
    c = NSGA2Individual(ScheduleChromosome(["C"], {"C": "M1"}), dummy_b, dummy_v, dummy_m, (11.0, 0.0, 48.0, 1.1), True, rank=1, crowding_distance=2.0)

    assert crowded_tournament_winner(a, b, rng) is a  # rank 1 beats rank 2 even with lower crowding
    assert crowded_tournament_winner(a, c, rng) is c  # same rank 1 -> higher crowding wins
    picked = nsga2_tournament_selection([b, c], tournament_size=2, rng=rng)
    assert picked.operation_sequence == ["C"]

    # Manual exact 2D HV: points [(1, 4), (3, 2)] against ref (5, 5) -> area = (3-1)*(5-4) + (5-3)*(5-2) = 2 + 6 = 8
    assert abs(_hv_recursive([(1.0, 4.0), (3.0, 2.0)], (5.0, 5.0)) - 8.0) < 1e-9
    # Uniformly spaced front has Spacing == 0.0
    sp = compute_spacing([(0.0, 1.0), (0.5, 0.5), (1.0, 0.0)], (0.0, 0.0), (1.0, 1.0))
    assert abs(sp) < 1e-9
