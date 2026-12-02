"""NSGA-II multi-objective Pareto analysis service integrating Phase 12 outputs."""

from typing import Any, Dict, List, Optional

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.utils.data_loader import load_csv_records, load_json_document


def get_nsga2_analysis(config: DashboardConfig = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Load Phase 12 Pareto front solutions, experiment runs, and individual schedule timelines."""
    pareto_csv = load_csv_records(config.phase12_data_dir / "nsga2_pareto_solutions.csv")
    runs_csv = load_csv_records(config.phase12_data_dir / "nsga2_experiment_results.csv")
    front_json = load_json_document(config.phase12_artifacts_dir / "pareto_schedules" / "pareto_front_schedules.json")
    summary_json = load_json_document(config.phase12_artifacts_dir / "experiment_reports" / "nsga2_experiment_summary.json")

    if not pareto_csv["ok"]:
        return {"ok": False, "error": pareto_csv["error"], "solutions": []}

    solutions: List[Dict[str, Any]] = []
    for r in pareto_csv["rows"]:
        solutions.append(
            {
                "solution_id": str(r["solution_id"]),
                "experiment_id": str(r["experiment_id"]),
                "makespan": float(r["makespan"]),
                "total_tardiness": float(r["total_tardiness"]),
                "total_cost": float(r["total_cost"]),
                "total_energy": float(r["total_energy"]),
                "machine_utilization_pct": float(r["machine_utilization_pct"]),
                "total_idle_time": float(r["total_idle_time"]),
                "on_time_orders": int(float(r["on_time_orders"])),
                "tardy_orders": int(float(r["tardy_orders"])),
                "feasibility": str(r["feasibility"]).lower() == "true",
                "rank": int(float(r["rank"])),
                "crowding_distance": r["crowding_distance"],
            }
        )

    sched_by_sol: Dict[str, List[Dict[str, Any]]] = {}
    if front_json["ok"] and isinstance(front_json["data"], dict):
        for sol in front_json["data"].get("solutions", []):
            sched_by_sol[str(sol["solution_id"])] = list(sol.get("operations", []))

    return {
        "ok": True,
        "error": None,
        "solutions": solutions,
        "schedules_by_solution_id": sched_by_sol,
        "experiment_runs": runs_csv["rows"] if runs_csv["ok"] else [],
        "summary": summary_json["data"] if summary_json["ok"] else None,
        "tradeoff_disclaimer": (
            "No single Pareto solution is universally optimal across all objectives: faster schedules "
            "(lower makespan) consume higher energy and hourly cost, whereas minimum cost/energy schedules "
            "extend total makespan. Selection depends on shop-floor priority weights."
        ),
    }
