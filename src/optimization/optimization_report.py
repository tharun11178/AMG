"""Exports Phase 11 GA schedules, comparison CSVs, SVG convergence/comparison plots, & reports."""

import argparse
import csv
from html import escape
import json
from pathlib import Path
from typing import Any, Dict, List, Sequence

from src.ml.evaluation.evaluation_visualization import save_grouped_bar_chart_svg
from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.optimization_metrics import run_multi_seed_experiments
from src.scheduling.gantt_visualization import _render_svg_gantt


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


def _save_convergence_svg(
    out_path: Path,
    best_run_history: List[Dict[str, Any]],
    seed: int,
    best_baseline_ms: float,
) -> Path:
    """Render SVG line chart showing GA Best Makespan and Population Avg Makespan across generations."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 780, 440
    x0, y0, pw, ph = 75.0, 55.0, 520.0, 315.0

    gens = [int(h["generation"]) for h in best_run_history]
    best_ms = [float(h["best_makespan"]) for h in best_run_history]
    avg_ms = [float(h["avg_makespan"]) for h in best_run_history]

    max_gen = max(1, max(gens))
    y_min = min(min(best_ms), best_baseline_ms) * 0.92
    y_max = max(max(avg_ms), best_baseline_ms) * 1.05

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width/2:.1f}" y="28" text-anchor="middle" font-family="Arial" font-size="15" font-weight="bold" fill="#0f172a">GA Convergence Curve — Best Seed ({seed}) vs Best Baseline</text>',
    ]

    for i in range(6):
        frac = i / 5.0
        gx = x0 + frac * pw
        gy = y0 + ph - frac * ph
        gv = 1 + frac * (max_gen - 1)
        yv = y_min + frac * (y_max - y_min)
        lines.append(f'<line x1="{gx:.1f}" y1="{y0:.1f}" x2="{gx:.1f}" y2="{y0+ph:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<line x1="{x0:.1f}" y1="{gy:.1f}" x2="{x0+pw:.1f}" y2="{gy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<text x="{gx:.1f}" y="{y0+ph+16:.1f}" text-anchor="middle" font-family="Arial" font-size="11" fill="#475569">{int(round(gv))}</text>')
        lines.append(f'<text x="{x0-8:.1f}" y="{gy+4:.1f}" text-anchor="end" font-family="Arial" font-size="11" fill="#475569">{yv:.1f}</text>')

    lines.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="none" stroke="#334155" stroke-width="1.5"/>')
    lines.append(f'<text x="{x0+pw/2:.1f}" y="{y0+ph+38:.1f}" text-anchor="middle" font-family="Arial" font-size="12" font-weight="bold" fill="#0f172a">Generation</text>')
    lines.append(f'<text x="20" y="{y0+ph/2:.1f}" text-anchor="middle" transform="rotate(-90 20 {y0+ph/2:.1f})" font-family="Arial" font-size="12" font-weight="bold" fill="#0f172a">Makespan (minutes)</text>')

    def sx(g: int) -> float:
        return x0 + ((g - 1) / max(1, max_gen - 1)) * pw

    def sy(v: float) -> float:
        return y0 + ph - ((v - y_min) / max(1e-9, y_max - y_min)) * ph

    # Baseline horizontal line
    by = sy(best_baseline_ms)
    lines.append(f'<line x1="{x0:.1f}" y1="{by:.1f}" x2="{x0+pw:.1f}" y2="{by:.1f}" stroke="#0d9488" stroke-width="1.8" stroke-dasharray="6,4"/>')

    avg_pts = " ".join(f"{sx(g):.1f},{sy(v):.1f}" for g, v in zip(gens, avg_ms))
    best_pts = " ".join(f"{sx(g):.1f},{sy(v):.1f}" for g, v in zip(gens, best_ms))
    lines.append(f'<polyline fill="none" stroke="#94a3b8" stroke-width="2" points="{avg_pts}"/>')
    lines.append(f'<polyline fill="none" stroke="#2563eb" stroke-width="2.6" points="{best_pts}"/>')

    # Legend
    lines.append('<line x1="610" y1="80" x2="632" y2="80" stroke="#2563eb" stroke-width="2.6"/>')
    lines.append('<text x="638" y="84" font-family="Arial" font-size="11" fill="#0f172a">GA Best Makespan</text>')
    lines.append('<line x1="610" y1="104" x2="632" y2="104" stroke="#94a3b8" stroke-width="2"/>')
    lines.append('<text x="638" y="108" font-family="Arial" font-size="11" fill="#0f172a">Population Avg</text>')
    lines.append('<line x1="610" y1="128" x2="632" y2="128" stroke="#0d9488" stroke-width="1.8" stroke-dasharray="5,3"/>')
    lines.append(f'<text x="638" y="132" font-family="Arial" font-size="11" fill="#0f172a">Best Baseline ({best_baseline_ms}m)</text>')
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def export_phase11_results(
    config: GAConfig,
    seeds: Sequence[int] = (42, 101, 202, 303, 404),
) -> Dict[str, Any]:
    """Run Phase 11 experiments and export all CSVs, schedules, plots, and summary reports."""
    results = run_multi_seed_experiments(config, seeds=seeds)
    best_run = results["best_run"]
    best_built = best_run.best_individual.built_schedule
    best_metrics = best_run.best_individual.metrics

    proc_dir = config.processed_output_dir
    art_dir = config.artifacts_output_dir
    proc_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("best_schedules", "convergence_plots", "comparison_plots", "experiment_reports"):
        (art_dir / sub).mkdir(parents=True, exist_ok=True)

    # 1. Export processed CSV outputs
    ga_schedule_rows = [
        {
            **r.best_individual.metrics.to_schedules_schema_dict(idx),
            "algorithm": f"GENETIC_ALGORITHM_SEED_{r.config.random_seed}",
            "schedule_stage": "OPTIMIZED_GA",
            "creation_time": r.total_runtime_seconds,
            "machine_utilization_pct": r.best_individual.metrics.machine_utilization_pct,
        }
        for idx, r in enumerate(results["ga_runs"], start=1)
    ]
    p_sched = _write_csv(proc_dir / "ga_schedules.csv", ga_schedule_rows)

    best_ops_rows = [op.to_detailed_dict() for op in best_built.operations]
    p_ops = _write_csv(proc_dir / "ga_schedule_operations.csv", best_ops_rows)

    all_history = [row for r in results["ga_runs"] for row in r.generation_history]
    p_hist = _write_csv(proc_dir / "ga_generation_history.csv", all_history)

    p_exp = _write_csv(proc_dir / "ga_experiment_results.csv", results["experiment_rows"])

    validation_rows = []
    for b in results["baseline_runs"]:
        vr = b["validation_report"]
        validation_rows.append(
            {
                "schedule_id": vr.schedule_id,
                "algorithm": vr.algorithm,
                "is_feasible": vr.is_feasible,
                "error_count": len(vr.errors),
                "warning_count": len(vr.warnings),
                "errors": "; ".join(vr.errors),
            }
        )
    for r in results["ga_runs"]:
        vr = r.best_individual.validation_report
        validation_rows.append(
            {
                "schedule_id": vr.schedule_id,
                "algorithm": f"GENETIC_ALGORITHM_S{r.config.random_seed}",
                "is_feasible": vr.is_feasible,
                "error_count": len(vr.errors),
                "warning_count": len(vr.warnings),
                "errors": "; ".join(vr.errors),
            }
        )
    p_val = _write_csv(proc_dir / "ga_validation_results.csv", validation_rows)
    p_cmp = _write_csv(proc_dir / "ga_baseline_comparison.csv", results["baseline_comparison_rows"])

    # 2. Export best schedule artifact & Gantt SVG
    best_json_path = art_dir / "best_schedules" / "best_ga_schedule.json"
    best_json_path.write_text(
        json.dumps(
            {
                "config": best_run.config.to_dict(),
                "summary": results["summary"],
                "metrics": best_metrics.to_flat_dict(),
                "operations": best_ops_rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    machine_ids = sorted(results["context"]["machines"].keys())
    gantt_svg_path = art_dir / "best_schedules" / "best_ga_gantt.svg"
    gantt_svg_path.write_text(_render_svg_gantt(best_built, best_metrics, machine_ids), encoding="utf-8")

    # 3. Export convergence & baseline comparison SVG plots
    conv_svg_path = _save_convergence_svg(
        art_dir / "convergence_plots" / "ga_convergence_curve.svg",
        best_run.generation_history,
        best_run.config.random_seed,
        results["summary"]["best_baseline_makespan"],
    )

    cmp_rows = results["baseline_comparison_rows"]
    cmp_labels = [row["algorithm"] for row in cmp_rows]
    ms_cmp_path = save_grouped_bar_chart_svg(
        art_dir / "comparison_plots" / "ga_vs_baseline_makespan.svg",
        "Phase 11 Baseline vs Genetic Algorithm — Makespan (minutes, lower is better)",
        "Makespan (minutes)",
        cmp_labels,
        {"mean_baseline": [float(r["makespan"]) for r in cmp_rows]},
    )
    util_cmp_path = save_grouped_bar_chart_svg(
        art_dir / "comparison_plots" / "ga_vs_baseline_utilization.svg",
        "Phase 11 Baseline vs Genetic Algorithm — Machine Utilization (%)",
        "Machine Utilization (%)",
        cmp_labels,
        {"domain_group_baseline": [float(r["machine_utilization_pct"]) for r in cmp_rows]},
        y_max_override=100.0,
    )

    # 4. Export JSON & Markdown experiment summaries
    summary_json_path = art_dir / "experiment_reports" / "ga_experiment_summary.json"
    summary_json_path.write_text(
        json.dumps(
            {
                "config": config.to_dict(),
                "summary": results["summary"],
                "baseline_comparison": results["baseline_comparison_rows"],
                "experiments": results["experiment_rows"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    md_lines = [
        "# AMG-DM Phase 11 — Genetic Algorithm Experiment Summary",
        "",
        f"- **Dataset:** `{config.dataset_version}` (`synthetic`, {results['summary']['n_orders']} orders, {results['summary']['n_operations']} operations, {results['summary']['n_machines']} machines)",
        f"- **Processing-Time Source:** `{config.processing_time_source}` (`{results['summary']['estimation_source_summary']}`)",
        f"- **Parameters:** `population_size={config.population_size}`, `generations={config.generations}`, `crossover_prob={config.crossover_probability}`, `mutation_prob={config.mutation_probability}`, `elite_count={config.elite_count}`, `tournament_size={config.tournament_size}`",
        f"- **Seeds Executed ({results['summary']['num_runs']} runs):** `{results['summary']['seeds']}`",
        f"- **GA Makespan Distribution:** Best = **{results['summary']['best_makespan']} min** (seed={results['summary']['best_seed']}), Mean = **{results['summary']['avg_makespan']} min**, Worst = **{results['summary']['worst_makespan']} min**, Std = **{results['summary']['std_makespan']} min**",
        f"- **Feasibility Rate:** {results['summary']['feasibility_rate']*100:.1f}%",
        "",
        "## Baseline vs GA Comparison Table",
        "",
        "| Algorithm | Makespan (min) | Total Tardiness (min) | Total Cost (INR) | Total Energy (kWh) | Utilization (%) | Feasible |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | :---: |",
    ]
    for r in results["baseline_comparison_rows"]:
        md_lines.append(
            f"| `{r['algorithm']}` | {r['makespan']} | {r['total_tardiness']} | {r['total_cost']} | {r['total_energy']} | {r['machine_utilization_pct']} | {r['feasibility']} |"
        )
    summary_md_path = art_dir / "experiment_reports" / "ga_experiment_summary.md"
    summary_md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "results": results,
        "exported_paths": {
            "ga_schedules": p_sched,
            "ga_schedule_operations": p_ops,
            "ga_generation_history": p_hist,
            "ga_experiment_results": p_exp,
            "ga_validation_results": p_val,
            "ga_baseline_comparison": p_cmp,
            "best_ga_schedule_json": best_json_path,
            "best_ga_gantt_svg": gantt_svg_path,
            "ga_convergence_svg": conv_svg_path,
            "ga_vs_baseline_makespan_svg": ms_cmp_path,
            "ga_vs_baseline_utilization_svg": util_cmp_path,
            "ga_experiment_summary_json": summary_json_path,
            "ga_experiment_summary_md": summary_md_path,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AMG-DM Phase 11 Genetic Algorithm Optimization & Benchmarks.")
    parser.add_argument("--version", default="v1")
    parser.add_argument("--population-size", type=int, default=50)
    parser.add_argument("--generations", type=int, default=100)
    parser.add_argument("--pt-source", default="ml_selected", choices=["ml_selected", "phase7_estimator", "fallback"])
    parser.add_argument("--seeds", type=int, nargs="+", default=[42, 101, 202, 303, 404])
    args = parser.parse_args()

    cfg = GAConfig(
        dataset_version=args.version,
        population_size=args.population_size,
        generations=args.generations,
        processing_time_source=args.pt_source,
    )
    out = export_phase11_results(cfg, seeds=args.seeds)
    print(json.dumps({"summary": out["results"]["summary"], "comparison": out["results"]["baseline_comparison_rows"]}, indent=2))


if __name__ == "__main__":
    main()
