"""Decoder, small manual FJSP verification, reproducibility, & integration tests for Phase 11."""

from dataclasses import dataclass
from pathlib import Path

from src.optimization.genetic_algorithm.chromosome import ScheduleChromosome
from src.optimization.genetic_algorithm.decoding import decode_chromosome
from src.optimization.genetic_algorithm.fitness import evaluate_chromosome_fitness
from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.genetic_algorithm.ga_engine import GeneticAlgorithmEngine
from src.optimization.optimization_report import export_phase11_results
from src.optimization.schedule_evaluator import load_optimization_context
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.schedule_validator import validate_schedule


@dataclass(frozen=True)
class _MockEstimate:
    operation_id: str
    machine_id: str
    processing_time: float
    estimation_source: str = "synthetic_manual_test"
    fallback_used: bool = False
    sample_count: int = 1


class _ManualEstimator:
    def __init__(self, durations: dict) -> None:
        self._d = durations

    def estimate(self, operation_id: str, machine_id: str) -> _MockEstimate:
        return _MockEstimate(operation_id, machine_id, float(self._d[(operation_id, machine_id)]))


def test_decoder_and_fitness_on_hand_verified_manual_fjsp() -> None:
    """Verify exact makespan, release times, precedence, and gap-free machine execution by hand."""
    machines = {
        "M1": {"machine_id": "M1", "hourly_cost": 600.0, "power_kw": 6.0},
        "M2": {"machine_id": "M2", "hourly_cost": 300.0, "power_kw": 3.0},
    }
    orders = {
        "O1": {"order_id": "O1", "release_time": 0.0, "due_time": 40.0},
        "O2": {"order_id": "O2", "release_time": 5.0, "due_time": 35.0},
    }
    operations = {
        "O1-01": {"operation_id": "O1-01", "order_id": "O1", "setup_time": 2.0},
        "O1-02": {"operation_id": "O1-02", "order_id": "O1", "setup_time": 2.0},
        "O2-01": {"operation_id": "O2-01", "order_id": "O2", "setup_time": 2.0},
    }
    edges = [("O1-01", "O1-02")]
    prec = PrecedenceManager(sorted(operations.keys()), edges)
    compat = {"O1-01": {"M1"}, "O1-02": {"M2"}, "O2-01": {"M1", "M2"}}
    est = _ManualEstimator({("O1-01", "M1"): 10.0, ("O1-02", "M2"): 12.0, ("O2-01", "M1"): 8.0, ("O2-01", "M2"): 15.0})
    ctx = {
        "machines": machines,
        "orders": orders,
        "operations": operations,
        "precedence_manager": prec,
        "precedence_edges": edges,
        "compat_machine_sets": compat,
        "estimator": est,
    }

    # Parallel optimal assignment: O1-01 on M1 [0,10], O1-02 on M2 [10,22], O2-01 on M1 [10,18] -> makespan = 22.0
    chrom = ScheduleChromosome(
        operation_sequence=["O1-01", "O2-01", "O1-02"],
        machine_assignment={"O1-01": "M1", "O1-02": "M2", "O2-01": "M1"},
    )
    ev = evaluate_chromosome_fitness(chrom, ctx, objective_name="makespan")
    assert ev.is_feasible is True
    assert ev.metrics.makespan == 22.0
    assert ev.metrics.total_tardiness == 0.0
    assert ev.fitness == round(1.0 / 23.0, 8)

    val = validate_schedule("MANUAL", "GA", ev.built_schedule.operations, machines, orders, operations, edges, compat)
    assert val.is_feasible is True


def test_reproducibility_and_fallback_when_ml_dir_missing(tmp_path: Path) -> None:
    cfg_a = GAConfig(
        dataset_version="v1",
        population_size=12,
        generations=10,
        random_seed=42,
        processing_time_source="ml_selected",
    )
    cfg_b = GAConfig(
        dataset_version="v1",
        population_size=12,
        generations=10,
        random_seed=42,
        processing_time_source="ml_selected",
    )
    res_a = GeneticAlgorithmEngine(cfg_a).run()
    res_b = GeneticAlgorithmEngine(cfg_b).run()

    assert res_a.best_individual.metrics.makespan == res_b.best_individual.metrics.makespan
    assert res_a.generation_history == res_b.generation_history
    assert "ml_selected" in res_a.estimation_source_summary

    # Missing selected ML folder falls back gracefully to Phase 7 estimator
    cfg_missing_ml = GAConfig(
        dataset_version="v1",
        population_size=8,
        generations=4,
        random_seed=42,
        processing_time_source="ml_selected",
        selected_ml_dir=tmp_path / "nonexistent_ml",
    )
    ctx_fb = load_optimization_context(cfg_missing_ml)
    assert ctx_fb["estimator"].ml_available is False
    res_fb = GeneticAlgorithmEngine(cfg_missing_ml, context=ctx_fb).run()
    assert res_fb.best_individual.is_feasible is True


def test_end_to_end_export_comparison_and_validation(tmp_path: Path) -> None:
    cfg = GAConfig(
        dataset_version="v1",
        population_size=12,
        generations=10,
        processing_time_source="phase7_estimator",
        processed_output_dir=tmp_path / "processed",
        artifacts_output_dir=tmp_path / "artifacts",
    )
    out = export_phase11_results(cfg, seeds=(42, 101))
    summary = out["results"]["summary"]
    assert summary["feasibility_rate"] == 1.0
    assert summary["best_makespan"] <= summary["best_baseline_makespan"]
    for key, path in out["exported_paths"].items():
        assert Path(path).exists(), f"Missing exported artifact {key}: {path}"
