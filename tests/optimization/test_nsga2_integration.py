"""Integration, Pareto correctness, decision support, & reproducibility tests for Phase 12 NSGA-II."""

from pathlib import Path

from src.optimization.nsga2.decision_support import summarize_pareto_tradeoffs
from src.optimization.nsga2.non_dominated_sorting import dominates
from src.optimization.nsga2.nsga2_config import NSGA2Config
from src.optimization.nsga2.nsga2_engine import NSGA2Engine
from src.optimization.nsga2.objective_evaluator import compute_independent_objectives
from src.optimization.nsga2_report import export_phase12_results
from src.optimization.schedule_evaluator import load_optimization_context


def test_nsga2_reproducibility_population_size_and_pareto_invariants() -> None:
    cfg_a = NSGA2Config(
        dataset_version="v1",
        population_size=12,
        generations=8,
        random_seed=42,
        processing_time_source="ml_selected",
    )
    cfg_b = NSGA2Config(
        dataset_version="v1",
        population_size=12,
        generations=8,
        random_seed=42,
        processing_time_source="ml_selected",
    )
    ctx_a = load_optimization_context(cfg_a)
    res_a = NSGA2Engine(cfg_a, context=ctx_a).run()
    res_b = NSGA2Engine(cfg_b).run()

    assert len(res_a.final_population) == 12
    assert len(res_a.pareto_solutions) >= 1
    assert [s.to_summary_dict() for s in res_a.pareto_solutions] == [s.to_summary_dict() for s in res_b.pareto_solutions]

    # Verify every Pareto solution is feasible, non-dominated, & matches decoded schedule objectives
    pf = res_a.pareto_solutions
    for i, sol in enumerate(pf):
        assert sol.feasibility is True
        assert sol.individual.validation_report.is_feasible is True
        recomputed = compute_independent_objectives(
            sol.individual.built_schedule,
            ctx_a["machines"],
            ctx_a["orders"],
        )
        assert sol.individual.objectives == recomputed
        for j, other in enumerate(pf):
            if i != j:
                assert not dominates(other.individual.objectives, sol.individual.objectives, True, True)

    tradeoffs = summarize_pareto_tradeoffs(pf)
    assert set(tradeoffs["selections"].keys()) == {
        "fastest_schedule",
        "lowest_tardiness_schedule",
        "lowest_cost_schedule",
        "lowest_energy_schedule",
        "balanced_utopia_schedule",
    }


def test_phase12_end_to_end_export_and_ga_comparison(tmp_path: Path) -> None:
    cfg = NSGA2Config(
        dataset_version="v1",
        population_size=12,
        generations=6,
        processing_time_source="phase7_estimator",
        processed_output_dir=tmp_path / "processed",
        artifacts_output_dir=tmp_path / "artifacts",
    )
    out = export_phase12_results(cfg, seeds=(42, 101))
    summary = out["results"]["summary"]
    assert summary["overall_feasibility_rate"] == 1.0
    assert summary["mean_pareto_front_size"] >= 1.0
    for key, path in out["exported_paths"].items():
        assert Path(path).exists(), f"Missing Phase 12 artifact {key}: {path}"
