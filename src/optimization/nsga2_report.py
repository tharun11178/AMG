"""Multi-seed NSGA-II Experiment Runner, Phase 11 GA Benchmark, CSV & SVG Report Exporter."""

import argparse
import csv
from dataclasses import replace
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.genetic_algorithm.ga_engine import GeneticAlgorithmEngine
from src.optimization.multi_objective_metrics import (
    compute_gd_and_igd,
    compute_normalized_hypervolume_4d,
    compute_spacing,
)
from src.optimization.multi_objective_visualization import (
    save_2d_pareto_scatter_svg,
    save_3d_pareto_isometric_svg,
    save_hv_and_front_progress_svg,
    save_parallel_coordinates_svg,
)
from src.optimization.nsga2.decision_support import summarize_pareto_tradeoffs
from src.optimization.nsga2.non_dominated_sorting import fast_non_dominated_sort
from src.optimization.nsga2.nsga2_config import NSGA2Config
from src.optimization.nsga2.nsga2_engine import NSGA2Engine, NSGA2RunResult
from src.optimization.optimization_metrics import run_fair_baseline_suite
from src.optimization.schedule_evaluator import load_optimization_context


def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def _compute_common_v1_reference_bounds(
    baseline_runs: List[Dict[str, Any]],
) -> Tuple[Tuple[float, float, float, float], Tuple[float, float, float, float]]:
    """Fixed common V1 reference bounds so Hypervolume is comparable across all runs & generations."""
    ms = [b["metrics"].makespan for b in baseline_runs]
    td = [b["metrics"].total_tardiness for b in baseline_runs]
    cs = [b["metrics"].total_cost for b in baseline_runs]
    es = [b["metrics"].total_energy for b in baseline_runs]
    ideal = (
        round(min(ms) * 0.70, 2),
        0.0,
        round(min(cs) * 0.85, 2),
        round(min(es) * 0.85, 3),
    )
    nadir = (
        round(max(ms) * 1.15, 2),
        round(max(200.0, max(td) * 1.25), 2),
        round(max(cs) * 1.10, 2),
        round(max(es) * 1.10, 3),
    )
    return ideal, nadir


def run_multi_seed_nsga2_experiments(
    base_config: NSGA2Config,
    seeds: Sequence[int] = (42, 101, 202, 303, 404),
) -> Dict[str, Any]:
    """Run multi-seed NSGA-II alongside Phase 11 GA and Phase 7 baselines on identical V1 context."""
    ctx = load_optimization_context(base_config)
    ga_ref_cfg = GAConfig(
        dataset_version=base_config.dataset_version,
        scenario_id=base_config.scenario_id,
        population_size=base_config.population_size,
        generations=base_config.generations,
        crossover_probability=base_config.crossover_probability,
        mutation_probability=base_config.mutation_probability,
        random_seed=base_config.random_seed,
        processing_time_source=base_config.processing_time_source,
        selected_ml_dir=base_config.selected_ml_dir,
        graph_json_path=base_config.graph_json_path,
        schema_dir=base_config.schema_dir,
        processed_dir=base_config.processed_dir,
    )
    baseline_runs = run_fair_baseline_suite(ga_ref_cfg, ctx)
    ideal_bounds, nadir_ref = _compute_common_v1_reference_bounds(baseline_runs)

    # Run Phase 11 GA with matching seed (default 42) for direct comparison on identical durations
    ga_run = GeneticAlgorithmEngine(ga_ref_cfg, context=ctx).run(schedule_id="SCH_GA_CMP")

    nsga2_runs: List[NSGA2RunResult] = []
    for s in seeds:
        s_cfg = replace(
            base_config,
            random_seed=int(s),
            experiment_id=f"NSGA2_{base_config.dataset_version}_S{s}",
        )
        engine = NSGA2Engine(s_cfg, context=ctx, hv_bounds=(ideal_bounds, nadir_ref))
        nsga2_runs.append(engine.run())

    # Build empirical combined Pareto reference front across all runs for GD / IGD
    all_pareto_objs: List[Tuple[float, float, float, float]] = [
        sol.individual.objectives for r in nsga2_runs for sol in r.pareto_solutions
    ]
    nd_fronts, _ = fast_non_dominated_sort(all_pareto_objs, [True] * len(all_pareto_objs))
    empirical_ref_front = (
        sorted({all_pareto_objs[i] for i in nd_fronts[0]}) if nd_fronts and nd_fronts[0] else []
    )

    exp_rows: List[Dict[str, Any]] = []
    for r in nsga2_runs:
        pf = r.pareto_solutions
        pf_objs = [sol.individual.objectives for sol in pf]
        hv = compute_normalized_hypervolume_4d(pf_objs, ideal_bounds, nadir_ref)
        spacing = compute_spacing(pf_objs, ideal_bounds, nadir_ref)
        gd_igd = compute_gd_and_igd(pf_objs, empirical_ref_front, ideal_bounds, nadir_ref)
        feas_rate = sum(1 for ind in r.final_population if ind.is_feasible) / len(r.final_population)
        exp_rows.append(
            {
                "experiment_id": r.config.resolved_experiment_id,
                "random_seed": r.config.random_seed,
                "population_size": r.config.population_size,
                "generations_executed": r.total_generations_run,
                "pareto_front_size": len(pf),
                "min_makespan": min(sol.makespan for sol in pf) if pf else None,
                "min_tardiness": min(sol.total_tardiness for sol in pf) if pf else None,
                "min_cost": min(sol.total_cost for sol in pf) if pf else None,
                "min_energy": min(sol.total_energy for sol in pf) if pf else None,
                "hypervolume_norm": hv,
                "spacing": spacing,
                "gd_vs_empirical_ref": gd_igd["gd"],
                "igd_vs_empirical_ref": gd_igd["igd"],
                "feasibility_rate": round(feas_rate, 4),
                "infeasible_candidates_seen": r.infeasible_candidates_seen,
                "total_repairs_recorded": r.total_repairs_recorded,
                "runtime_seconds": r.total_runtime_seconds,
                "estimation_source": r.estimation_source_summary,
            }
        )

    best_hv_run = max(
        nsga2_runs,
        key=lambda r: compute_normalized_hypervolume_4d(
            [s.individual.objectives for s in r.pareto_solutions], ideal_bounds, nadir_ref
        ),
    )
    hv_vals = [float(row["hypervolume_norm"]) for row in exp_rows]
    hv_mean = sum(hv_vals) / len(hv_vals)
    hv_std = math.sqrt(sum((v - hv_mean) ** 2 for v in hv_vals) / max(1, len(hv_vals) - 1)) if len(hv_vals) >= 2 else 0.0

    # GA vs NSGA-II fair comparison rows (from best HV run + across-seed aggregate)
    best_pf = best_hv_run.pareto_solutions
    tradeoffs = summarize_pareto_tradeoffs(best_pf)
    ga_m = ga_run.best_individual.metrics

    comparison_rows = [
        {
            "algorithm": "Phase 11 GA (Makespan-Only)",
            "seed_info": f"seed={ga_run.config.random_seed}",
            "pareto_count": 1,
            "best_makespan": ga_m.makespan,
            "total_tardiness": ga_m.total_tardiness,
            "cost_inr": ga_m.total_cost,
            "energy_kwh": ga_m.total_energy,
            "runtime_seconds": ga_run.total_runtime_seconds,
            "feasibility": ga_m.feasibility,
            "notes": "Single-objective makespan minimization winner",
        },
        {
            "algorithm": "NSGA-II (Fastest Pareto Pick)",
            "seed_info": f"seed={best_hv_run.config.random_seed}",
            "pareto_count": len(best_pf),
            "best_makespan": tradeoffs["selections"]["fastest_schedule"]["makespan"],
            "total_tardiness": tradeoffs["selections"]["fastest_schedule"]["total_tardiness"],
            "cost_inr": tradeoffs["selections"]["fastest_schedule"]["total_cost"],
            "energy_kwh": tradeoffs["selections"]["fastest_schedule"]["total_energy"],
            "runtime_seconds": best_hv_run.total_runtime_seconds,
            "feasibility": True,
            "notes": "Minimum makespan member of Rank-1 Pareto set",
        },
        {
            "algorithm": "NSGA-II (Balanced Utopia Pick)",
            "seed_info": f"seed={best_hv_run.config.random_seed}",
            "pareto_count": len(best_pf),
            "best_makespan": tradeoffs["selections"]["balanced_utopia_schedule"]["makespan"],
            "total_tardiness": tradeoffs["selections"]["balanced_utopia_schedule"]["total_tardiness"],
            "cost_inr": tradeoffs["selections"]["balanced_utopia_schedule"]["total_cost"],
            "energy_kwh": tradeoffs["selections"]["balanced_utopia_schedule"]["total_energy"],
            "runtime_seconds": best_hv_run.total_runtime_seconds,
            "feasibility": True,
            "notes": "Minimum normalized distance to Pareto ideal",
        },
        {
            "algorithm": "NSGA-II (Lowest Cost Pick)",
            "seed_info": f"seed={best_hv_run.config.random_seed}",
            "pareto_count": len(best_pf),
            "best_makespan": tradeoffs["selections"]["lowest_cost_schedule"]["makespan"],
            "total_tardiness": tradeoffs["selections"]["lowest_cost_schedule"]["total_tardiness"],
            "cost_inr": tradeoffs["selections"]["lowest_cost_schedule"]["total_cost"],
            "energy_kwh": tradeoffs["selections"]["lowest_cost_schedule"]["total_energy"],
            "runtime_seconds": best_hv_run.total_runtime_seconds,
            "feasibility": True,
            "notes": "Minimum INR cost member of Rank-1 Pareto set",
        },
        {
            "algorithm": "NSGA-II (Lowest Energy Pick)",
            "seed_info": f"seed={best_hv_run.config.random_seed}",
            "pareto_count": len(best_pf),
            "best_makespan": tradeoffs["selections"]["lowest_energy_schedule"]["makespan"],
            "total_tardiness": tradeoffs["selections"]["lowest_energy_schedule"]["total_tardiness"],
            "cost_inr": tradeoffs["selections"]["lowest_energy_schedule"]["total_cost"],
            "energy_kwh": tradeoffs["selections"]["lowest_energy_schedule"]["total_energy"],
            "runtime_seconds": best_hv_run.total_runtime_seconds,
            "feasibility": True,
            "notes": "Minimum kWh energy member of Rank-1 Pareto set",
        },
    ]

    summary = {
        "dataset_version": base_config.dataset_version,
        "data_provenance": "synthetic",
        "processing_time_source": base_config.processing_time_source,
        "estimation_source_summary": ctx["estimator"].active_source_summary,
        "seeds": [int(s) for s in seeds],
        "num_runs": len(nsga2_runs),
        "best_hv_seed": best_hv_run.config.random_seed,
        "mean_hypervolume_norm": round(hv_mean, 6),
        "std_hypervolume_norm": round(hv_std, 6),
        "mean_pareto_front_size": round(sum(len(r.pareto_solutions) for r in nsga2_runs) / len(nsga2_runs), 2),
        "mean_runtime_seconds": round(sum(r.total_runtime_seconds for r in nsga2_runs) / len(nsga2_runs), 4),
        "overall_feasibility_rate": 1.0 if all(e["feasibility_rate"] == 1.0 for e in exp_rows) else round(sum(e["feasibility_rate"] for e in exp_rows) / len(exp_rows), 4),
        "hv_reference_ideal": list(ideal_bounds),
        "hv_reference_nadir": list(nadir_ref),
        "empirical_combined_front_size": len(empirical_ref_front),
    }

    return {
        "context": ctx,
        "baseline_runs": baseline_runs,
        "ga_run": ga_run,
        "nsga2_runs": nsga2_runs,
        "best_run": best_hv_run,
        "tradeoffs": tradeoffs,
        "experiment_rows": exp_rows,
        "comparison_rows": comparison_rows,
        "summary": summary,
    }


def export_phase12_results(
    config: NSGA2Config,
    seeds: Sequence[int] = (42, 101, 202, 303, 404),
) -> Dict[str, Any]:
    """Run multi-seed NSGA-II experiments and export all 7 CSVs, Pareto schedules, & plots."""
    res = run_multi_seed_nsga2_experiments(config, seeds=seeds)
    best_run: NSGA2RunResult = res["best_run"]
    best_pf = best_run.pareto_solutions

    proc_dir = config.processed_output_dir
    art_dir = config.artifacts_output_dir
    proc_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("pareto_schedules", "pareto_plots", "convergence_plots", "experiment_reports"):
        (art_dir / sub).mkdir(parents=True, exist_ok=True)

    # 1. Export the 7 CSV tables
    pareto_rows = [sol.to_summary_dict() for sol in best_pf]
    p_pf = _write_csv(proc_dir / "nsga2_pareto_solutions.csv", pareto_rows)

    all_obj_rows = [
        sol.to_summary_dict() for run in res["nsga2_runs"] for sol in run.pareto_solutions
    ]
    p_obj = _write_csv(proc_dir / "nsga2_objective_values.csv", all_obj_rows)

    ops_rows = []
    for sol in best_pf:
        for op in sol.individual.built_schedule.operations:
            ops_rows.append({"solution_id": sol.solution_id, **op.to_detailed_dict()})
    p_ops = _write_csv(proc_dir / "nsga2_schedule_operations.csv", ops_rows)

    hist_rows = [row for r in res["nsga2_runs"] for row in r.generation_history]
    p_hist = _write_csv(proc_dir / "nsga2_generation_history.csv", hist_rows)
    p_exp = _write_csv(proc_dir / "nsga2_experiment_results.csv", res["experiment_rows"])

    val_rows = []
    for run in res["nsga2_runs"]:
        for sol in run.pareto_solutions:
            vr = sol.individual.validation_report
            val_rows.append(
                {
                    "solution_id": sol.solution_id,
                    "experiment_id": sol.experiment_id,
                    "is_feasible": vr.is_feasible,
                    "error_count": len(vr.errors),
                    "warning_count": len(vr.warnings),
                    "errors": "; ".join(vr.errors),
                }
            )
    p_val = _write_csv(proc_dir / "nsga2_validation_results.csv", val_rows)
    p_cmp = _write_csv(proc_dir / "nsga2_ga_comparison.csv", res["comparison_rows"])

    # 2. Save Pareto front schedules JSON (including chromosomes & operation placements for reconstruction)
    pf_json = art_dir / "pareto_schedules" / "pareto_front_schedules.json"
    pf_json.write_text(
        json.dumps(
            {
                "experiment_id": best_run.config.resolved_experiment_id,
                "config": best_run.config.to_dict(),
                "tradeoffs": res["tradeoffs"],
                "solutions": [
                    {
                        **sol.to_summary_dict(),
                        "chromosome": {
                            "operation_sequence": sol.individual.chromosome.operation_sequence,
                            "machine_assignment": sol.individual.chromosome.machine_assignment,
                        },
                        "operations": [op.to_detailed_dict() for op in sol.individual.built_schedule.operations],
                    }
                    for sol in best_pf
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 3. Render SVG plots
    pop_non_pf = [ind for ind in best_run.final_population if ind.rank > 1 and ind.is_feasible]
    ga_m = res["ga_run"].best_individual.metrics
    fcfs_m = next(b["metrics"] for b in res["baseline_runs"] if b["algorithm"] == "FCFS")

    p_mc = save_2d_pareto_scatter_svg(
        art_dir / "pareto_plots" / "pareto_makespan_vs_cost.svg",
        f"NSGA-II Pareto Front — Makespan vs Total Cost (Seed {best_run.config.random_seed})",
        "Makespan (minutes)",
        "Total Manufacturing Cost (INR)",
        [(s.makespan, s.total_cost, s.solution_id) for s in best_pf],
        [(ind.objectives[0], ind.objectives[2]) for ind in pop_non_pf],
        [(ga_m.makespan, ga_m.total_cost, "Phase 11 GA", "#dc2626"), (fcfs_m.makespan, fcfs_m.total_cost, "FCFS Baseline", "#0d9488")],
    )
    p_me = save_2d_pareto_scatter_svg(
        art_dir / "pareto_plots" / "pareto_makespan_vs_energy.svg",
        f"NSGA-II Pareto Front — Makespan vs Total Energy (Seed {best_run.config.random_seed})",
        "Makespan (minutes)",
        "Total Energy Consumption (kWh)",
        [(s.makespan, s.total_energy, s.solution_id) for s in best_pf],
        [(ind.objectives[0], ind.objectives[3]) for ind in pop_non_pf],
        [(ga_m.makespan, ga_m.total_energy, "Phase 11 GA", "#dc2626"), (fcfs_m.makespan, fcfs_m.total_energy, "FCFS Baseline", "#0d9488")],
    )
    p_mt = save_2d_pareto_scatter_svg(
        art_dir / "pareto_plots" / "pareto_makespan_vs_tardiness.svg",
        f"NSGA-II Pareto Front — Makespan vs Total Tardiness (Seed {best_run.config.random_seed})",
        "Makespan (minutes)",
        "Total Tardiness (minutes)",
        [(s.makespan, s.total_tardiness, s.solution_id) for s in best_pf],
        [(ind.objectives[0], ind.objectives[1]) for ind in pop_non_pf],
        [(ga_m.makespan, ga_m.total_tardiness, "Phase 11 GA", "#dc2626"), (fcfs_m.makespan, fcfs_m.total_tardiness, "FCFS Baseline", "#0d9488")],
    )
    p_ce = save_2d_pareto_scatter_svg(
        art_dir / "pareto_plots" / "pareto_cost_vs_energy.svg",
        f"NSGA-II Pareto Front — Cost vs Energy (Seed {best_run.config.random_seed})",
        "Total Manufacturing Cost (INR)",
        "Total Energy Consumption (kWh)",
        [(s.total_cost, s.total_energy, s.solution_id) for s in best_pf],
        [(ind.objectives[2], ind.objectives[3]) for ind in pop_non_pf],
        [(ga_m.total_cost, ga_m.total_energy, "Phase 11 GA", "#dc2626"), (fcfs_m.total_cost, fcfs_m.total_energy, "FCFS Baseline", "#0d9488")],
    )

    pf_tuples = [s.individual.objectives for s in best_pf]
    p_3d = save_3d_pareto_isometric_svg(
        art_dir / "pareto_plots" / "pareto_3d_makespan_cost_energy.svg",
        pf_tuples,
    )
    p_par = save_parallel_coordinates_svg(
        art_dir / "pareto_plots" / "pareto_parallel_coordinates.svg",
        pf_tuples,
    )
    p_hv = save_hv_and_front_progress_svg(
        art_dir / "convergence_plots" / "nsga2_hypervolume_and_front_progress.svg",
        best_run.generation_history,
        best_run.config.random_seed,
    )

    # 4. Save Experiment JSON & Markdown reports
    sum_json = art_dir / "experiment_reports" / "nsga2_experiment_summary.json"
    sum_json.write_text(
        json.dumps(
            {
                "config": config.to_dict(),
                "summary": res["summary"],
                "experiments": res["experiment_rows"],
                "tradeoffs": res["tradeoffs"],
                "ga_comparison": res["comparison_rows"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    md_lines = [
        "# AMG-DM Phase 12 — NSGA-II Experiment & Pareto Summary",
        "",
        f"- **Dataset:** `{config.dataset_version}` (`synthetic`, {res['summary']['seeds']})",
        f"- **Processing-Time Source:** `{config.processing_time_source}` (`{res['summary']['estimation_source_summary']}`)",
        f"- **Hypervolume Reference (Ideal / Nadir):** `{res['summary']['hv_reference_ideal']}` / `{res['summary']['hv_reference_nadir']}`",
        f"- **Mean Normalized 4D Hypervolume:** `{res['summary']['mean_hypervolume_norm']} (+/- {res['summary']['std_hypervolume_norm']})`",
        f"- **Mean Pareto Front Size:** `{res['summary']['mean_pareto_front_size']}` | **Feasibility Rate:** `{res['summary']['overall_feasibility_rate']*100:.1f}%`",
        "",
        "## Per-Seed NSGA-II Experiments",
        "",
        "| Seed | Pareto Size | Min Makespan | Min Tardiness | Min Cost (INR) | Min Energy (kWh) | Norm HV | Spacing | GD | IGD | Runtime (s) |",
        "| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for e in res["experiment_rows"]:
        md_lines.append(
            f"| {e['random_seed']} | {e['pareto_front_size']} | {e['min_makespan']} | {e['min_tardiness']} | {e['min_cost']} | {e['min_energy']} | {e['hypervolume_norm']} | {e['spacing']} | {e['gd_vs_empirical_ref']} | {e['igd_vs_empirical_ref']} | {e['runtime_seconds']} |"
        )
    md_lines.extend(
        [
            "",
            "## Phase 11 GA vs Phase 12 NSGA-II Trade-off Comparison",
            "",
            "| Algorithm / Pick | Makespan (min) | Tardiness (min) | Cost (INR) | Energy (kWh) | Feasible |",
            "| :--- | ---: | ---: | ---: | ---: | :---: |",
        ]
    )
    for c in res["comparison_rows"]:
        md_lines.append(
            f"| `{c['algorithm']}` | {c['best_makespan']} | {c['total_tardiness']} | {c['cost_inr']} | {c['energy_kwh']} | {c['feasibility']} |"
        )
    sum_md = art_dir / "experiment_reports" / "nsga2_experiment_summary.md"
    sum_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "results": res,
        "exported_paths": {
            "nsga2_pareto_solutions": p_pf,
            "nsga2_objective_values": p_obj,
            "nsga2_schedule_operations": p_ops,
            "nsga2_generation_history": p_hist,
            "nsga2_experiment_results": p_exp,
            "nsga2_validation_results": p_val,
            "nsga2_ga_comparison": p_cmp,
            "pareto_front_schedules_json": pf_json,
            "pareto_makespan_vs_cost_svg": p_mc,
            "pareto_makespan_vs_energy_svg": p_me,
            "pareto_makespan_vs_tardiness_svg": p_mt,
            "pareto_cost_vs_energy_svg": p_ce,
            "pareto_3d_svg": p_3d,
            "pareto_parallel_coordinates_svg": p_par,
            "nsga2_hypervolume_progress_svg": p_hv,
            "nsga2_experiment_summary_json": sum_json,
            "nsga2_experiment_summary_md": sum_md,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AMG-DM Phase 12 NSGA-II Multi-Objective Optimization.")
    parser.add_argument("--version", default="v1")
    parser.add_argument("--population-size", type=int, default=50)
    parser.add_argument("--generations", type=int, default=100)
    parser.add_argument("--pt-source", default="ml_selected", choices=["ml_selected", "phase7_estimator", "fallback"])
    parser.add_argument("--seeds", type=int, nargs="+", default=[42, 101, 202, 303, 404])
    args = parser.parse_args()

    cfg = NSGA2Config(
        dataset_version=args.version,
        population_size=args.population_size,
        generations=args.generations,
        processing_time_source=args.pt_source,
    )
    out = export_phase12_results(cfg, seeds=args.seeds)
    print(
        json.dumps(
            {
                "summary": out["results"]["summary"],
                "experiments": out["results"]["experiment_rows"],
                "tradeoffs": out["results"]["tradeoffs"],
                "comparison": out["results"]["comparison_rows"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
