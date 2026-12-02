"""Unit tests for Phase 11 GA chromosome, repair, population, selection, crossover, mutation, & elitism."""

import random

import pytest

from src.optimization.genetic_algorithm.chromosome import (
    ScheduleChromosome,
    validate_chromosome_structure,
)
from src.optimization.genetic_algorithm.crossover import crossover_chromosomes
from src.optimization.genetic_algorithm.elitism import preserve_elites
from src.optimization.genetic_algorithm.fitness import EvaluatedIndividual
from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.genetic_algorithm.mutation import (
    mutate_chromosome,
    mutate_machine_assignment,
    mutate_sequence,
)
from src.optimization.genetic_algorithm.population import generate_initial_population
from src.optimization.genetic_algorithm.repair import repair_chromosome
from src.optimization.genetic_algorithm.selection import tournament_selection
from src.optimization.genetic_algorithm.termination import TerminationChecker
from src.optimization.schedule_evaluator import load_optimization_context
from src.scheduling.metrics import ScheduleMetrics
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.schedule_builder import BuiltSchedule
from src.scheduling.schedule_validator import ScheduleValidationReport


def _tiny_problem():
    ops = {
        "O1-01": {"operation_id": "O1-01", "order_id": "O1"},
        "O1-02": {"operation_id": "O1-02", "order_id": "O1"},
        "O2-01": {"operation_id": "O2-01", "order_id": "O2"},
        "O2-02": {"operation_id": "O2-02", "order_id": "O2"},
    }
    expected = set(ops.keys())
    compat = {
        "O1-01": {"M1", "M2"},
        "O1-02": {"M2"},
        "O2-01": {"M1", "M2"},
        "O2-02": {"M1"},
    }
    prec = PrecedenceManager(sorted(expected), [("O1-01", "O1-02"), ("O2-01", "O2-02")])
    return ops, expected, compat, prec


def test_chromosome_validation_and_repair_mechanisms() -> None:
    _, expected, compat, prec = _tiny_problem()

    valid = ScheduleChromosome(
        operation_sequence=["O1-01", "O2-01", "O1-02", "O2-02"],
        machine_assignment={"O1-01": "M1", "O1-02": "M2", "O2-01": "M2", "O2-02": "M1"},
    )
    assert validate_chromosome_structure(valid, expected, compat, prec) == []

    # Missing, duplicate, reversed precedence, and incompatible machine
    broken = ScheduleChromosome(
        operation_sequence=["O1-02", "O1-01", "O1-01", "O2-01"],
        machine_assignment={"O1-01": "M1", "O1-02": "M1", "O2-01": "M2", "O2-02": "M1"},
    )
    errs = validate_chromosome_structure(broken, expected, compat, prec)
    assert len(errs) >= 3

    repaired = repair_chromosome(broken, expected, compat, prec)
    assert validate_chromosome_structure(repaired, expected, compat, prec) == []
    assert repaired.repair_count >= 3

    # Unrepairable cycle raises
    cyclic_prec = PrecedenceManager(["A", "B"], [("A", "B"), ("B", "A")])
    with pytest.raises(ValueError):
        repair_chromosome(
            ScheduleChromosome(["A", "B"], {"A": "M1", "B": "M1"}),
            {"A", "B"},
            {"A": {"M1"}, "B": {"M1"}},
            cyclic_prec,
        )


def test_crossover_and_mutation_preserve_validity() -> None:
    ops, expected, compat, prec = _tiny_problem()
    rng = random.Random(42)

    p1 = ScheduleChromosome(
        operation_sequence=["O1-01", "O1-02", "O2-01", "O2-02"],
        machine_assignment={"O1-01": "M1", "O1-02": "M2", "O2-01": "M1", "O2-02": "M1"},
    )
    p2 = ScheduleChromosome(
        operation_sequence=["O2-01", "O2-02", "O1-01", "O1-02"],
        machine_assignment={"O1-01": "M2", "O1-02": "M2", "O2-01": "M2", "O2-02": "M1"},
    )

    c1, c2 = crossover_chromosomes(p1, p2, ops, compat, prec, rng, crossover_probability=1.0)
    assert validate_chromosome_structure(c1, expected, compat, prec) == []
    assert validate_chromosome_structure(c2, expected, compat, prec) == []

    m_seq = mutate_sequence(c1, expected, compat, prec, rng)
    assert validate_chromosome_structure(m_seq, expected, compat, prec) == []

    m_mach = mutate_machine_assignment(c1, compat, rng)
    assert validate_chromosome_structure(m_mach, expected, compat, prec) == []
    assert m_mach.machine_assignment != c1.machine_assignment

    m_both = mutate_chromosome(c2, expected, compat, prec, rng, mutation_probability=1.0)
    assert validate_chromosome_structure(m_both, expected, compat, prec) == []


def test_population_diversity_selection_elitism_and_termination() -> None:
    cfg = GAConfig(dataset_version="v1", population_size=12, generations=5, random_seed=42, processing_time_source="phase7_estimator")
    ctx = load_optimization_context(cfg)
    rng = random.Random(42)

    pop = generate_initial_population(cfg, ctx, rng)
    assert len(pop) == 12
    op_set = set(ctx["operations"].keys())
    compat_sets = ctx["compat_machine_sets"]
    prec = ctx["precedence_manager"]
    for ch in pop:
        assert validate_chromosome_structure(ch, op_set, compat_sets, prec) == []
    assert len({ch.canonical_signature() for ch in pop}) >= 5

    # Dummy evaluated individuals for selection & elitism verification
    dummy_built = BuiltSchedule("S", "SC", "GA", "ga", 1, [], 0.0, 0)
    dummy_val = ScheduleValidationReport("S", "GA", True)
    evals = []
    for idx, ch in enumerate(pop[:4]):
        ms = 100.0 + idx * 50.0
        m = ScheduleMetrics("S", "SC", "GA", "ga", True, ms, ms, 0.0, 0, 5, 50.0, 10.0, 100.0, 10.0, 0.0, 0, {}, {})
        evals.append(EvaluatedIndividual(ch, dummy_built, dummy_val, m, "makespan", ms, 1.0 / (1.0 + ms), True))

    elites = preserve_elites(evals, elite_count=2)
    assert len(elites) == 2
    assert elites[0].canonical_signature() == pop[0].canonical_signature()

    picked = tournament_selection(evals, tournament_size=4, rng=rng)
    assert picked.canonical_signature() == pop[0].canonical_signature()

    term = TerminationChecker(max_generations=10, no_improvement_patience=2)
    term.update_best(100.0)
    assert term.should_stop(1) == (False, "continue")
    term.update_best(100.0)
    term.update_best(100.0)
    assert term.should_stop(3) == (True, "convergence_patience_reached")
    assert TerminationChecker(max_generations=3).should_stop(3) == (True, "max_generations_reached")
