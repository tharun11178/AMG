"""Simulation CSV export, reporting, and optional execution visualization."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from src.simulation.factory_state import FactoryState
from src.simulation.simulation_metrics import SimulationMetrics

# Exact 8 columns from Phase 3 data/schemas/simulation_runs_schema.json
SIMULATION_RUNS_COLUMNS = [
    "simulation_id",
    "scenario_id",
    "schedule_id",
    "random_seed",
    "data_provenance",
    "simulation_start",
    "simulation_end",
    "status",
]


def _write_csv(path: Path, fieldnames: List[str], rows: List[Dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def render_simulation_visualizations(
    run_result: Dict[str, Any],
    all_runs: List[Dict[str, Any]],
    artifact_dir: Path,
) -> Dict[str, str]:
    """Optionally generate execution Gantt, machine utilization, and order progress plots."""
    artifact_dir.mkdir(parents=True, exist_ok=True)
    outputs: Dict[str, str] = {}
    state: FactoryState = run_result["factory_state"]
    metrics: SimulationMetrics = run_result["metrics"]

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        # 1. Operation execution Gantt chart for primary run (e.g., SCH001 FCFS)
        machine_ids = sorted(state.machines.keys())
        y_pos = {m: i for i, m in enumerate(machine_ids)}
        palette = {"O001": "#2563eb", "O002": "#059669", "O003": "#d97706", "O004": "#7c3aed", "O005": "#dc2626"}

        fig, ax = plt.subplots(figsize=(13, 5.2))
        for op in state.operations.values():
            if op.actual_start_time is None or op.actual_end_time is None:
                continue
            color = palette.get(op.order_id, "#0891b2")
            ax.barh(
                y=y_pos[op.assigned_machine_id],
                width=op.processing_duration,
                left=op.actual_start_time,
                height=0.55,
                color=color,
                edgecolor="white",
            )
            ax.text(
                op.actual_start_time + op.processing_duration / 2,
                y_pos[op.assigned_machine_id],
                op.operation_id if op.processing_duration >= 20 else op.operation_id.split("-")[-1],
                ha="center",
                va="center",
                color="white",
                fontsize=7.5,
                fontweight="bold",
            )
        ax.set_yticks(list(y_pos.values()))
        ax.set_yticklabels(machine_ids)
        ax.invert_yaxis()
        ax.set_xlabel("Simulated Time (minutes)")
        ax.set_title(f"Simulated Execution Timeline — {metrics.schedule_id} ({metrics.algorithm}, Makespan={metrics.makespan} min)")
        ax.grid(axis="x", linestyle=":", alpha=0.5)
        gantt_path = artifact_dir / f"execution_timeline_{metrics.schedule_id}.png"
        fig.tight_layout()
        fig.savefig(gantt_path, dpi=150)
        plt.close(fig)
        outputs["execution_timeline"] = str(gantt_path)

        # 2. Machine utilization bar chart across simulated schedules
        fig2, ax2 = plt.subplots(figsize=(10, 4.8))
        algos = [r["metrics"].algorithm for r in all_runs]
        utils = [r["metrics"].average_machine_utilization_pct for r in all_runs]
        bars = ax2.bar(algos, utils, color=["#2563eb", "#64748b", "#059669", "#d97706"])
        for b, u in zip(bars, utils):
            ax2.text(b.get_x() + b.get_width() / 2, u + 1.0, f"{u:.1f}%", ha="center", fontsize=9, fontweight="bold")
        ax2.set_ylim(0, max(utils + [60]) * 1.15)
        ax2.set_ylabel("Average Machine Utilization (%)")
        ax2.set_title("Simulated Machine Utilization Across Baseline Schedules (v1)")
        util_path = artifact_dir / "machine_utilization_comparison.png"
        fig2.tight_layout()
        fig2.savefig(util_path, dpi=150)
        plt.close(fig2)
        outputs["utilization_comparison"] = str(util_path)

        # 3. Order completion vs due time chart for primary run
        fig3, ax3 = plt.subplots(figsize=(10, 4.8))
        order_ids = sorted(state.orders.keys())
        comp_times = [float(state.orders[o].order_completion_time or 0.0) for o in order_ids]
        due_times = [float(state.orders[o].due_time) for o in order_ids]
        x = list(range(len(order_ids)))
        ax3.bar([i - 0.18 for i in x], comp_times, width=0.35, label="Actual Completion (min)", color="#2563eb")
        ax3.bar([i + 0.18 for i in x], due_times, width=0.35, label="Due Date (min)", color="#94a3b8")
        ax3.set_xticks(x)
        ax3.set_xticklabels(order_ids)
        ax3.set_ylabel("Simulated Time (minutes)")
        ax3.set_title(f"Order Completion vs Due Time — {metrics.schedule_id} ({metrics.algorithm})")
        ax3.legend()
        order_path = artifact_dir / f"order_progress_{metrics.schedule_id}.png"
        fig3.tight_layout()
        fig3.savefig(order_path, dpi=150)
        plt.close(fig3)
        outputs["order_progress"] = str(order_path)

    except Exception as exc:
        outputs["visualization_warning"] = f"Optional matplotlib rendering skipped: {exc}"

    return outputs


def export_simulation_outputs(
    runs: List[Dict[str, Any]],
    output_dir: Path,
    report_dir: Path,
    artifact_dir: Path,
    render_visuals: bool = True,
) -> Dict[str, Any]:
    """Export all Phase 8 CSV tables, JSON/Markdown reports, and optional visualizations."""
    sim_run_rows: List[Dict[str, Any]] = []
    event_rows: List[Dict[str, Any]] = []
    exec_rows: List[Dict[str, Any]] = []
    machine_hist_rows: List[Dict[str, Any]] = []
    order_prog_rows: List[Dict[str, Any]] = []
    metrics_rows: List[Dict[str, Any]] = []

    for run in runs:
        state: FactoryState = run["factory_state"]
        metrics: SimulationMetrics = run["metrics"]

        sim_run_rows.append(run["simulation_run_record"])
        event_rows.extend(run["logs"])
        exec_rows.extend(run["execution_records"])
        for m_id in sorted(state.machines):
            for hist in state.machines[m_id].history:
                entry = dict(hist)
                entry["simulation_id"] = state.simulation_id
                machine_hist_rows.append(entry)
        for o_id in sorted(state.orders):
            o_dict = state.orders[o_id].to_dict()
            o_dict["simulation_id"] = state.simulation_id
            o_dict["tardiness"] = round(
                max(0.0, float(o_dict["order_completion_time"] or 0.0) - float(o_dict["due_time"])), 2
            )
            order_prog_rows.append(o_dict)
        metrics_rows.append(metrics.to_flat_dict())

    exported: Dict[str, Path] = {}
    exported["simulation_runs"] = _write_csv(output_dir / "simulation_runs.csv", SIMULATION_RUNS_COLUMNS, sim_run_rows)
    if event_rows:
        exported["simulation_events"] = _write_csv(
            output_dir / "simulation_events.csv", list(event_rows[0].keys()), event_rows
        )
    if exec_rows:
        exported["operation_execution"] = _write_csv(
            output_dir / "operation_execution.csv", list(exec_rows[0].keys()), exec_rows
        )
    if machine_hist_rows:
        exported["machine_state_history"] = _write_csv(
            output_dir / "machine_state_history.csv", list(machine_hist_rows[0].keys()), machine_hist_rows
        )
    if order_prog_rows:
        exported["order_progress"] = _write_csv(
            output_dir / "order_progress.csv", list(order_prog_rows[0].keys()), order_prog_rows
        )
    if metrics_rows:
        exported["simulation_metrics"] = _write_csv(
            output_dir / "simulation_metrics.csv", list(metrics_rows[0].keys()), metrics_rows
        )

    visuals: Dict[str, str] = {}
    if render_visuals and runs:
        visuals = render_simulation_visualizations(runs[0], runs, artifact_dir)

    report_dir.mkdir(parents=True, exist_ok=True)
    report_payload = {
        "runs_count": len(runs),
        "metrics": [r["metrics"].to_flat_dict() for r in runs],
        "per_machine_details": [
            {
                "simulation_id": r["metrics"].simulation_id,
                "algorithm": r["metrics"].algorithm,
                "busy_time": r["metrics"].per_machine_busy_time,
                "idle_time": r["metrics"].per_machine_idle_time,
                "utilization_pct": r["metrics"].per_machine_utilization_pct,
            }
            for r in runs
        ],
        "visualizations": visuals,
    }
    json_rep = report_dir / "simulation_report.json"
    json_rep.write_text(json.dumps(report_payload, indent=2), encoding="utf-8")
    exported["simulation_report_json"] = json_rep

    logs_summary = {
        "total_log_entries_across_runs": len(event_rows),
        "sample_first_run_logs": runs[0]["logs"][:15] if runs else [],
    }
    logs_rep = report_dir / "execution_logs_summary.json"
    logs_rep.write_text(json.dumps(logs_summary, indent=2), encoding="utf-8")
    exported["execution_logs_summary_json"] = logs_rep

    md_rep = report_dir / "simulation_summary.md"
    md_rep.write_text(_build_markdown_report(runs, visuals), encoding="utf-8")
    exported["simulation_summary_md"] = md_rep

    return {"exported_paths": {k: str(v) for k, v in exported.items()}, "visualizations": visuals}


def _build_markdown_report(runs: List[Dict[str, Any]], visuals: Dict[str, str]) -> str:
    lines = [
        "# AMG-DM Phase 8 Factory Simulation Summary (`v1`)",
        "",
        "| Sim ID | Schedule | Algorithm | Ops Executed | Orders Completed | Makespan (min) | Tardiness (min) | Avg Util (%) | Mean Wait (min) | Mean Plan-vs-Actual Dev |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in runs:
        m: SimulationMetrics = r["metrics"]
        lines.append(
            f"| `{m.simulation_id}` | `{m.schedule_id}` | `{m.algorithm}` | {m.operations_executed} | {m.orders_completed} | {m.makespan} | {m.total_tardiness} | {m.average_machine_utilization_pct} | {m.mean_waiting_time} | {m.mean_completion_deviation} |"
        )
    lines.append("")
    if visuals:
        lines.append("## Generated Visualizations")
        for k, v in visuals.items():
            lines.append(f"- `{k}`: `{v}`")
    lines.append("")
    return "\n".join(lines)
