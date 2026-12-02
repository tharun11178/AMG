"""Factory Overview integration service unifying V1 datasets, validation, and simulation state."""

from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.utils.data_loader import load_csv_records, load_json_document
from src.manufacturing_genome.graph_loader import load_cleaned_datasets


def get_factory_overview(config: DashboardConfig = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Load verified factory entities, simulation KPIs, active disruption summary, & GA snapshot."""
    try:
        datasets = load_cleaned_datasets(
            processed_dir=config.processed_v1_dir,
            schema_dir=config.schema_dir,
        )
    except Exception as exc:
        return {"ok": False, "error": f"Failed loading cleaned datasets: {exc}"}

    machines: List[Dict[str, Any]] = list(datasets.get("machines", []))
    orders: List[Dict[str, Any]] = list(datasets.get("orders", []))
    products: List[Dict[str, Any]] = list(datasets.get("products", []))
    operations: List[Dict[str, Any]] = list(datasets.get("operations", []))
    machine_events: List[Dict[str, Any]] = list(datasets.get("machine_events", []))

    machine_status_counts = Counter(str(m.get("status", "UNKNOWN")).upper() for m in machines)
    order_status_counts = Counter(str(o.get("order_status", "UNKNOWN")).upper() for o in orders)

    # Simulation summary (Phase 8 FCFS execution baseline) & GA best schedule (Phase 11)
    sim_rep = load_json_document(config.simulation_reports_dir / "simulation_report.json")
    ga_rep = load_json_document(config.phase11_artifacts_dir / "best_schedules" / "best_ga_schedule.json")
    val_rep = load_json_document(config.validation_reports_dir / "validation_report.json")
    disr_events_csv = load_csv_records(config.phase13_data_dir / "disruption_events.csv")

    sim_metrics = sim_rep["data"]["metrics"] if sim_rep["ok"] and isinstance(sim_rep["data"], dict) else []
    fcfs_sim = next((m for m in sim_metrics if m.get("algorithm") == "FCFS"), sim_metrics[0] if sim_metrics else None)
    ga_metrics = ga_rep["data"].get("metrics") if ga_rep["ok"] and isinstance(ga_rep["data"], dict) else None

    # Compute workload breakdown per machine from Phase 11 best schedule if available
    ga_ops = ga_rep["data"].get("operations", []) if ga_rep["ok"] and isinstance(ga_rep["data"], dict) else []
    per_m_ops: Dict[str, int] = Counter(str(op.get("machine_id", "")) for op in ga_ops)
    per_m_busy: Dict[str, float] = {}
    for op in ga_ops:
        mid = str(op.get("machine_id", ""))
        per_m_busy[mid] = round(per_m_busy.get(mid, 0.0) + float(op.get("processing_time", 0.0)), 2)

    ga_makespan = float(ga_metrics["makespan"]) if ga_metrics and "makespan" in ga_metrics else None
    enriched_machines = []
    for m in machines:
        mid = str(m["machine_id"])
        busy_min = per_m_busy.get(mid, 0.0)
        util_pct = round(100.0 * busy_min / ga_makespan, 1) if ga_makespan and ga_makespan > 0 else None
        row = dict(m)
        row["planned_ops_ga"] = per_m_ops.get(mid, 0)
        row["planned_busy_min_ga"] = busy_min
        row["planned_utilization_pct_ga"] = util_pct
        enriched_machines.append(row)

    # Real vs Phase 13 disruption counts cleanly separated
    active_p13_events = len(disr_events_csv["rows"]) if disr_events_csv["ok"] else 0

    return {
        "ok": True,
        "error": None,
        "kpis": {
            "total_machines": len(machines),
            "available_machines": machine_status_counts.get("AVAILABLE", 0) + machine_status_counts.get("IDLE", 0),
            "busy_machines": machine_status_counts.get("BUSY", 0) + machine_status_counts.get("RUNNING", 0),
            "offline_machines": machine_status_counts.get("DOWN", 0) + machine_status_counts.get("OFFLINE", 0) + machine_status_counts.get("MAINTENANCE", 0),
            "total_orders": len(orders),
            "completed_orders": order_status_counts.get("COMPLETED", 0),
            "pending_orders": len(orders) - order_status_counts.get("COMPLETED", 0),
            "total_operations": len(operations),
            "total_products": len(products),
            "current_schedule_makespan": ga_makespan,
            "current_schedule_tardiness": float(ga_metrics["total_tardiness"]) if ga_metrics and "total_tardiness" in ga_metrics else None,
            "machine_utilization_pct": float(ga_metrics["machine_utilization_pct"]) if ga_metrics and "machine_utilization_pct" in ga_metrics else None,
            "sim_fcfs_makespan": float(fcfs_sim["makespan"]) if fcfs_sim else None,
            "historical_machine_events": len(machine_events),
            "simulated_disruption_events_p13": active_p13_events,
        },
        "machines": enriched_machines,
        "orders": orders,
        "products": products,
        "operations": operations,
        "validation_summary": val_rep["data"] if val_rep["ok"] else None,
        "simulation_metrics": sim_metrics,
        "ga_metrics": ga_metrics,
    }
