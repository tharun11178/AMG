"""CSV, JSON, and Markdown exporter for Phase 7 schedules, validation, and comparison reports."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from src.scheduling.metrics import ScheduleMetrics
from src.scheduling.schedule_builder import BuiltSchedule
from src.scheduling.schedule_validator import ScheduleValidationReport

SCHEDULES_COLUMNS = [
    "schedule_id",
    "parent_schedule_id",
    "scenario_id",
    "algorithm",
    "schedule_stage",
    "schedule_version",
    "creation_time",
    "makespan",
    "total_tardiness",
    "total_cost",
    "total_energy",
    "feasibility",
]

SCHEDULE_OPERATIONS_COLUMNS = [
    "schedule_id",
    "operation_id",
    "machine_id",
    "start_time",
    "end_time",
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


def export_scheduling_results(
    runs: List[Dict[str, Any]],
    output_dir: Path,
    report_dir: Path,
) -> Dict[str, Path]:
    """Export schedules, operations, metrics, validation reports, and algorithm comparisons."""
    output_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    schedule_rows: List[Dict[str, Any]] = []
    schedule_op_rows: List[Dict[str, Any]] = []
    detailed_op_rows: List[Dict[str, Any]] = []
    metrics_rows: List[Dict[str, Any]] = []
    validation_rows: List[Dict[str, Any]] = []
    comparison_rows: List[Dict[str, Any]] = []
    validation_details: List[Dict[str, Any]] = []

    for run in runs:
        built: BuiltSchedule = run["built_schedule"]
        metrics: ScheduleMetrics = run["metrics"]
        val_rep: ScheduleValidationReport = run["validation_report"]

        schedule_rows.append(metrics.to_schedules_schema_dict(built.schedule_version))
        for op in built.operations:
            schedule_op_rows.append(op.to_schema_dict())
            detailed_op_rows.append(op.to_detailed_dict())

        metrics_rows.append(metrics.to_flat_dict())
        validation_rows.append(
            {
                "schedule_id": val_rep.schedule_id,
                "algorithm": val_rep.algorithm,
                "is_feasible": val_rep.is_feasible,
                "error_count": len(val_rep.errors),
                "warning_count": len(val_rep.warnings),
                "expected_operations": val_rep.info.get("expected_operations", 0),
                "scheduled_operations": val_rep.info.get("scheduled_operations", 0),
                "fallback_estimates_used": val_rep.info.get("fallback_estimates_used", 0),
            }
        )
        comparison_rows.append(
            {
                "schedule_id": metrics.schedule_id,
                "algorithm": metrics.algorithm,
                "machine_strategy": metrics.machine_strategy,
                "makespan": metrics.makespan,
                "total_completion_time": metrics.total_completion_time,
                "total_tardiness": metrics.total_tardiness,
                "tardy_orders": metrics.tardy_orders,
                "on_time_orders": metrics.on_time_orders,
                "machine_utilization_pct": metrics.machine_utilization_pct,
                "total_idle_time": metrics.total_idle_time,
                "total_cost": metrics.total_cost,
                "total_energy": metrics.total_energy,
                "runtime_seconds": metrics.runtime_seconds,
                "feasibility": metrics.feasibility,
            }
        )
        validation_details.append(val_rep.to_dict())

    paths: Dict[str, Path] = {}
    paths["schedules"] = _write_csv(output_dir / "schedules.csv", SCHEDULES_COLUMNS, schedule_rows)
    paths["schedule_operations"] = _write_csv(
        output_dir / "schedule_operations.csv", SCHEDULE_OPERATIONS_COLUMNS, schedule_op_rows
    )
    if detailed_op_rows:
        paths["schedule_operations_detailed"] = _write_csv(
            output_dir / "schedule_operations_detailed.csv",
            list(detailed_op_rows[0].keys()),
            detailed_op_rows,
        )
    if metrics_rows:
        paths["schedule_metrics"] = _write_csv(
            output_dir / "schedule_metrics.csv", list(metrics_rows[0].keys()), metrics_rows
        )
    if validation_rows:
        paths["schedule_validation_report"] = _write_csv(
            output_dir / "schedule_validation_report.csv", list(validation_rows[0].keys()), validation_rows
        )
    if comparison_rows:
        paths["algorithm_comparison"] = _write_csv(
            output_dir / "algorithm_comparison.csv", list(comparison_rows[0].keys()), comparison_rows
        )

    # Reports under data/reports/scheduling/
    comp_json_path = report_dir / "algorithm_comparison.json"
    comp_json_path.write_text(json.dumps(comparison_rows, indent=2), encoding="utf-8")
    paths["comparison_json"] = comp_json_path

    val_json_path = report_dir / "schedule_validation_details.json"
    val_json_path.write_text(json.dumps(validation_details, indent=2), encoding="utf-8")
    paths["validation_json"] = val_json_path

    md_path = report_dir / "scheduling_summary.md"
    md_path.write_text(_build_markdown_summary(runs, comparison_rows), encoding="utf-8")
    paths["scheduling_summary_md"] = md_path

    return paths


def _build_markdown_summary(runs: List[Dict[str, Any]], comparison_rows: List[Dict[str, Any]]) -> str:
    lines = [
        "# AMG-DM Phase 7 Baseline Scheduling Summary",
        "",
        "| Schedule ID | Algorithm | Makespan (min) | Total Tardiness (min) | Tardy Orders | On-Time Orders | Utilization (%) | Total Cost (INR) | Total Energy (kWh) | Feasible |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in comparison_rows:
        lines.append(
            f"| `{row['schedule_id']}` | `{row['algorithm']}` | {row['makespan']} | {row['total_tardiness']} | {row['tardy_orders']} | {row['on_time_orders']} | {row['machine_utilization_pct']} | {row['total_cost']} | {row['total_energy']} | `{row['feasibility']}` |"
        )
    lines.append("")
    lines.append(
        "> Different dispatching rules prioritize different objectives (e.g., EDD targets due dates while SPT targets shorter operations). None is universally superior across all scenarios."
    )
    lines.append("")
    return "\n".join(lines)
