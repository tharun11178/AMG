"""Multi-seed GA experiment aggregation and fair Phase 7 baseline benchmarking."""

from dataclasses import replace
import math
from typing import Any, Dict, List, Sequence

from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.genetic_algorithm.ga_engine import GARunResult, GeneticAlgorithmEngine
from src.optimization.schedule_evaluator import evaluate_built_schedule, load_optimization_context
from src.scheduling.schedule_builder import build_schedule
from src.scheduling.scheduling_config import SUPPORTED_ALGORITHMS


def run_fair_baseline_suite(
    base_config: GAConfig,
    ctx: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Run Phase 7 FCFS, SPT, EDD, and PRIORITY using the exact same context and duration estimates."""
    baseline_runs: List[Dict[str, Any]] = []
    for idx, algo in enumerate(SUPPORTED_ALGORITHMS, start=1):
        built = build_schedule(
            schedule_id=f"BASE_{algo}",
            scenario_id=base_config.scenario_id,
            algorithm=algo,
            machine_strategy="earliest_completion_time",
            schedule_version=idx,
            machines=ctx["machines"],
            orders=ctx["orders"],
            operations=ctx["operations"],
            precedence_manager=ctx["precedence_manager"],
            compatibility_map=ctx["compat_with_scores"],
            estimator=ctx["estimator"],
        )
        val_report, metrics = evaluate_built_schedule(built, ctx)
        baseline_runs.append(
            {
                "algorithm": algo,
                "built_schedule": built,
                "validation_report": val_report,
                "metrics": metrics,
            }
        )
    return baseline_runs


def run_multi_seed_experiments(
    base_config: GAConfig,
    seeds: Sequence[int] = (42, 101, 202, 303, 404),
) -> Dict[str, Any]:
    """Run baseline suite + multi-seed GA runs on identical V1 data and summarize distributions."""
    ctx = load_optimization_context(base_config)
    baseline_runs = run_fair_baseline_suite(base_config, ctx)

    ga_runs: List[GARunResult] = []
    for run_idx, seed in enumerate(seeds, start=1):
        seed_cfg = replace(base_config, random_seed=int(seed))
        engine = GeneticAlgorithmEngine(seed_cfg, context=ctx)
        ga_res = engine.run(schedule_id=f"SCH_GA_S{seed}")
        ga_runs.append(ga_res)

    makespans = [r.best_individual.metrics.makespan for r in ga_runs]
    runtimes = [r.total_runtime_seconds for r in ga_runs]
    feasible_flags = [r.best_individual.is_feasible for r in ga_runs]

    mean_ms = sum(makespans) / len(makespans)
    std_ms = (
        math.sqrt(sum((x - mean_ms) ** 2 for x in makespans) / (len(makespans) - 1))
        if len(makespans) >= 2
        else 0.0
    )

    best_run = min(
        ga_runs,
        key=lambda r: (not r.best_individual.is_feasible, r.best_individual.metrics.makespan, r.best_individual.metrics.total_tardiness),
    )

    experiment_rows: List[Dict[str, Any]] = []
    for run in ga_runs:
        m = run.best_individual.metrics
        experiment_rows.append(
            {
                "algorithm": "GENETIC_ALGORITHM",
                "random_seed": run.config.random_seed,
                "objective": run.config.objective,
                "population_size": run.config.population_size,
                "generations_configured": run.config.generations,
                "generations_executed": run.total_generations_run,
                "termination_reason": run.termination_reason,
                "makespan": m.makespan,
                "total_tardiness": m.total_tardiness,
                "tardy_orders": m.tardy_orders,
                "on_time_orders": m.on_time_orders,
                "total_completion_time": m.total_completion_time,
                "machine_utilization_pct": m.machine_utilization_pct,
                "total_idle_time": m.total_idle_time,
                "total_cost": m.total_cost,
                "total_energy": m.total_energy,
                "feasibility": m.feasibility,
                "runtime_seconds": run.total_runtime_seconds,
                "total_repairs_recorded": run.total_repairs_recorded,
                "estimation_source": run.estimation_source_summary,
            }
        )

    baseline_comparison_rows: List[Dict[str, Any]] = []
    for b in baseline_runs:
        m = b["metrics"]
        baseline_comparison_rows.append(
            {
                "algorithm": m.algorithm,
                "makespan": m.makespan,
                "total_tardiness": m.total_tardiness,
                "tardy_orders": m.tardy_orders,
                "on_time_orders": m.on_time_orders,
                "total_completion_time": m.total_completion_time,
                "machine_utilization_pct": m.machine_utilization_pct,
                "total_idle_time": m.total_idle_time,
                "total_cost": m.total_cost,
                "total_energy": m.total_energy,
                "feasibility": m.feasibility,
                "runtime_seconds": m.runtime_seconds,
                "notes": f"Phase 7 heuristic ({base_config.processing_time_source})",
            }
        )

    bm = best_run.best_individual.metrics
    baseline_comparison_rows.append(
        {
            "algorithm": "GA (Best Run)",
            "makespan": bm.makespan,
            "total_tardiness": bm.total_tardiness,
            "tardy_orders": bm.tardy_orders,
            "on_time_orders": bm.on_time_orders,
            "total_completion_time": bm.total_completion_time,
            "machine_utilization_pct": bm.machine_utilization_pct,
            "total_idle_time": bm.total_idle_time,
            "total_cost": bm.total_cost,
            "total_energy": bm.total_energy,
            "feasibility": bm.feasibility,
            "runtime_seconds": best_run.total_runtime_seconds,
            "notes": f"seed={best_run.config.random_seed}, {base_config.processing_time_source}",
        }
    )
    baseline_comparison_rows.append(
        {
            "algorithm": f"GA (Mean of {len(ga_runs)} Seeds)",
            "makespan": round(mean_ms, 2),
            "total_tardiness": round(sum(r.best_individual.metrics.total_tardiness for r in ga_runs) / len(ga_runs), 2),
            "tardy_orders": round(sum(r.best_individual.metrics.tardy_orders for r in ga_runs) / len(ga_runs), 2),
            "on_time_orders": round(sum(r.best_individual.metrics.on_time_orders for r in ga_runs) / len(ga_runs), 2),
            "total_completion_time": round(sum(r.best_individual.metrics.total_completion_time for r in ga_runs) / len(ga_runs), 2),
            "machine_utilization_pct": round(sum(r.best_individual.metrics.machine_utilization_pct for r in ga_runs) / len(ga_runs), 2),
            "total_idle_time": round(sum(r.best_individual.metrics.total_idle_time for r in ga_runs) / len(ga_runs), 2),
            "total_cost": round(sum(r.best_individual.metrics.total_cost for r in ga_runs) / len(ga_runs), 2),
            "total_energy": round(sum(r.best_individual.metrics.total_energy for r in ga_runs) / len(ga_runs), 4),
            "feasibility": all(feasible_flags),
            "runtime_seconds": round(sum(runtimes) / len(runtimes), 4),
            "notes": f"std_makespan={round(std_ms, 4)}",
        }
    )

    summary = {
        "dataset_version": base_config.dataset_version,
        "data_provenance": "synthetic",
        "processing_time_source": base_config.processing_time_source,
        "estimation_source_summary": ctx["estimator"].active_source_summary,
        "ml_selected_available": ctx["estimator"].ml_available,
        "n_operations": len(ctx["operations"]),
        "n_orders": len(ctx["orders"]),
        "n_machines": len(ctx["machines"]),
        "seeds": [int(s) for s in seeds],
        "num_runs": len(ga_runs),
        "best_makespan": round(min(makespans), 2),
        "best_seed": best_run.config.random_seed,
        "avg_makespan": round(mean_ms, 2),
        "worst_makespan": round(max(makespans), 2),
        "std_makespan": round(std_ms, 4),
        "avg_runtime_seconds": round(sum(runtimes) / len(runtimes), 4),
        "feasibility_rate": round(sum(1 for f in feasible_flags if f) / len(feasible_flags), 4),
        "best_baseline_algorithm": min(baseline_runs, key=lambda b: b["metrics"].makespan)["algorithm"],
        "best_baseline_makespan": min(b["metrics"].makespan for b in baseline_runs),
    }

    return {
        "context": ctx,
        "baseline_runs": baseline_runs,
        "ga_runs": ga_runs,
        "best_run": best_run,
        "experiment_rows": experiment_rows,
        "baseline_comparison_rows": baseline_comparison_rows,
        "summary": summary,
    }
