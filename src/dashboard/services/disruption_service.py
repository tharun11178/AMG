"""Phase 13 Disruption browsing and validated live simulation execution service."""

from typing import Any, Dict, List

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.utils.data_loader import load_csv_records
from src.dashboard.utils.validation import validate_disruption_form
from src.disruptions.disruption_config import DisruptionConfig
from src.disruptions.disruption_engine import simulate_normal_vs_disrupted
from src.disruptions.disruption_generator import (
    build_manual_disruptions,
    generate_random_disruptions,
)
from src.disruptions.disruption_scheduler import load_schedule_for_disruption
from src.manufacturing_genome.graph_loader import load_cleaned_datasets


def get_stored_disruptions(config: DashboardConfig = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Load Phase 13 recorded disruption impacts, events, affected operations & orders."""
    impacts = load_csv_records(config.phase13_data_dir / "disruption_impact_metrics.csv")
    events = load_csv_records(config.phase13_data_dir / "disruption_events.csv")
    aff_ops = load_csv_records(config.phase13_data_dir / "affected_operations.csv")
    aff_orders = load_csv_records(config.phase13_data_dir / "affected_orders.csv")
    return {
        "ok": impacts["ok"],
        "error": impacts["error"],
        "impact_metrics": impacts["rows"],
        "events": events["rows"],
        "affected_operations": aff_ops["rows"],
        "affected_orders": aff_orders["rows"],
    }


def run_live_disruption_simulation(
    schedule_source: str,
    event_type: str,
    machine_id: str,
    operation_id: str,
    start_time: float,
    duration: float,
    severity: str,
    interruption_policy: str,
    random_seed: int,
    config: DashboardConfig = DEFAULT_CONFIG,
    mode: str = "manual",
) -> Dict[str, Any]:
    """Validate parameters strictly and execute live Phase 13 disruption simulation."""
    try:
        ds = load_cleaned_datasets(config.processed_v1_dir, config.schema_dir)
    except Exception as exc:
        return {"ok": False, "errors": [f"Dataset loading failed: {exc}"]}

    machines = {str(r["machine_id"]): r for r in ds["machines"]}
    orders = {str(r["order_id"]): r for r in ds["orders"]}
    operations = {str(r["operation_id"]): r for r in ds["operations"]}
    edges = [(str(r["predecessor_operation_id"]), str(r["successor_operation_id"])) for r in ds["operation_precedence"]]
    compat_sets: Dict[str, set] = {}
    for row in ds["operation_machine_compatibility"]:
        if row.get("compatible"):
            compat_sets.setdefault(str(row["operation_id"]), set()).add(str(row["machine_id"]))

    if mode == "manual":
        ok, errs = validate_disruption_form(
            event_type=event_type,
            machine_id=machine_id,
            operation_id=operation_id,
            start_time=start_time,
            duration=duration,
            severity=severity,
            policy=interruption_policy,
            seed=random_seed,
            valid_machines=set(machines),
            valid_operations=set(operations),
        )
        if not ok:
            return {"ok": False, "errors": errs}

    d_cfg = DisruptionConfig(
        dataset_version=config.dataset_version,
        schedule_source=schedule_source,
        interruption_policy=interruption_policy,
        random_seed=random_seed,
        schema_dir=config.schema_dir,
        processed_dir=config.processed_v1_dir,
        graph_json_path=config.graph_json_path,
        phase11_best_schedule_json=config.phase11_artifacts_dir / "best_schedules" / "best_ga_schedule.json",
        phase12_pareto_json=config.phase12_artifacts_dir / "pareto_schedules" / "pareto_front_schedules.json",
    )

    try:
        sched_id, algo, sched_ops = load_schedule_for_disruption(d_cfg)
        planned_windows = {op.operation_id: (float(op.start_time), float(op.end_time), op.machine_id) for op in sched_ops}
        if mode == "synthetic_random":
            events = generate_random_disruptions(
                num_disruptions=2,
                scenario_id=d_cfg.scenario_id,
                candidate_machines=sorted(machines),
                candidate_operations=sorted(operations),
                start_time_range=(40.0, 250.0),
                duration_range=(20.0, 60.0),
                random_seed=random_seed,
                operation_planned_windows=planned_windows,
            )
        else:
            spec: Dict[str, Any] = {
                "event_id": "LIVE_E01",
                "event_type": event_type,
                "start_time": float(start_time),
                "duration": float(duration),
                "severity": severity,
                "description": f"Live dashboard {mode} disruption ({event_type}).",
            }
            if event_type == "PROCESSING_DELAY":
                spec["operation_id"] = operation_id
                # Infer planned machine from loaded schedule
                planned_op = next((o for o in sched_ops if o.operation_id == operation_id), None)
                spec["machine_id"] = planned_op.machine_id if planned_op else machine_id
            else:
                spec["machine_id"] = machine_id
            events = build_manual_disruptions([spec], set(machines), set(operations), d_cfg.scenario_id)

        sim = simulate_normal_vs_disrupted(
            experiment_id="LIVE_SIM_DASHBOARD",
            schedule_id=sched_id,
            scenario_id=d_cfg.scenario_id,
            algorithm=algo,
            scheduled_operations=sched_ops,
            machines=machines,
            orders=orders,
            operations=operations,
            precedence_edges=edges,
            compatibility_sets=compat_sets,
            disruptions=events,
            config=d_cfg,
        )
    except Exception as exc:
        return {"ok": False, "errors": [f"Simulation execution failed: {exc}"]}

    return {
        "ok": True,
        "errors": [],
        "mode": mode,
        "schedule_id": sched_id,
        "algorithm": algo,
        "events": [e.to_dict() for e in sim["disruptions"]],
        "raw_events": sim["disruptions"],
        "impact_metrics": sim["impact_metrics"],
        "affected_operations": sim["affected_operations"],
        "affected_orders": sim["affected_orders"],
        "baseline_ops": sched_ops,
        "disrupted_records": sim["disrupted_result"]["execution_records"],
    }
