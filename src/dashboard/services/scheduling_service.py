"""Schedule comparison and Gantt data service integrating Phase 7 baselines and Phase 11 GA."""

from typing import Any, Dict, List, Optional

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.utils.data_loader import load_csv_records, load_json_document


def get_scheduling_overview(config: DashboardConfig = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Load Phase 7 (FCFS/SPT/EDD/PRIORITY) and Phase 11 (GA) schedules separately with exact estimator tags."""
    p7_metrics_res = load_csv_records(config.schedules_v1_dir / "schedule_metrics.csv")
    p7_ops_res = load_csv_records(config.schedules_v1_dir / "schedule_operations_detailed.csv")
    p11_ga_json = load_json_document(config.phase11_artifacts_dir / "best_schedules" / "best_ga_schedule.json")
    p11_comp_csv = load_csv_records(config.phase11_data_dir / "ga_baseline_comparison.csv")
    p11_runs_csv = load_csv_records(config.phase11_data_dir / "ga_experiment_results.csv")

    schedules_by_algo: Dict[str, Dict[str, Any]] = {}

    if p7_ops_res["ok"] and p7_metrics_res["ok"]:
        m_map = {str(r["algorithm"]): r for r in p7_metrics_res["rows"]}
        ops_grouped: Dict[str, List[Dict[str, Any]]] = {}
        for row in p7_ops_res["rows"]:
            ops_grouped.setdefault(str(row["scheduling_algorithm"]), []).append(row)
        for algo in ("FCFS", "SPT", "EDD", "PRIORITY"):
            if algo in m_map:
                m_row = m_map[algo]
                schedules_by_algo[algo] = {
                    "algorithm": algo,
                    "schedule_id": m_row.get("schedule_id", algo),
                    "estimation_source": "Phase 7 Historical/Fallback Estimator",
                    "provenance": "simulated",
                    "makespan": float(m_row["makespan"]),
                    "total_tardiness": float(m_row["total_tardiness"]),
                    "tardy_orders": int(float(m_row["tardy_orders"])),
                    "machine_utilization_pct": float(m_row["machine_utilization_pct"]),
                    "total_cost": float(m_row["total_cost"]),
                    "total_energy": float(m_row["total_energy"]),
                    "feasibility": str(m_row["feasibility"]).lower() == "true",
                    "operations": sorted(
                        ops_grouped.get(algo, []),
                        key=lambda x: (float(x["start_time"]), str(x["machine_id"])),
                    ),
                }

    if p11_ga_json["ok"] and isinstance(p11_ga_json["data"], dict):
        gm = p11_ga_json["data"].get("metrics", {})
        g_ops = p11_ga_json["data"].get("operations", [])
        schedules_by_algo["GA"] = {
            "algorithm": "GA",
            "schedule_id": gm.get("schedule_id", "SCH_GA_S42"),
            "estimation_source": "ml_selected_linear_regression",
            "provenance": "optimized",
            "makespan": float(gm["makespan"]),
            "total_tardiness": float(gm["total_tardiness"]),
            "tardy_orders": int(gm["tardy_orders"]),
            "machine_utilization_pct": float(gm["machine_utilization_pct"]),
            "total_cost": float(gm["total_cost"]),
            "total_energy": float(gm["total_energy"]),
            "feasibility": bool(gm.get("feasibility", True)),
            "operations": sorted(
                g_ops,
                key=lambda x: (float(x["start_time"]), str(x["machine_id"])),
            ),
        }

    return {
        "ok": len(schedules_by_algo) > 0,
        "error": None if schedules_by_algo else "No baseline or GA schedules found.",
        "algorithms": list(schedules_by_algo.keys()),
        "schedules_by_algo": schedules_by_algo,
        "ml_aligned_comparison": p11_comp_csv["rows"] if p11_comp_csv["ok"] else [],
        "phase7_metrics": p7_metrics_res["rows"] if p7_metrics_res["ok"] else [],
        "ga_seed_runs": p11_runs_csv["rows"] if p11_runs_csv["ok"] else [],
    }


def filter_schedule_operations(
    operations: List[Dict[str, Any]],
    machine_filter: str = "ALL",
    order_filter: str = "ALL",
    status_filter: str = "ALL",
) -> List[Dict[str, Any]]:
    """Filter schedule operations cleanly by machine, order, and assignment status."""
    filtered: List[Dict[str, Any]] = []
    for op in operations:
        if machine_filter != "ALL" and str(op.get("machine_id", "")) != machine_filter:
            continue
        if order_filter != "ALL" and str(op.get("order_id", "")) != order_filter:
            continue
        if status_filter != "ALL" and str(op.get("assignment_status", "")) != status_filter:
            continue
        filtered.append(op)
    return filtered
