"""Phase 14 stored rescheduling inspection & live Selective vs Full comparison service."""

from dataclasses import replace
from typing import Any, Dict, List

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.utils.data_loader import load_csv_records, load_json_document
from src.dashboard.utils.validation import validate_disruption_form
from src.disruptions.disruption_generator import build_manual_disruptions
from src.rescheduling.rescheduling_config import ReschedulingConfig
from src.rescheduling.rescheduling_engine import (
    load_baseline_schedule,
    load_rescheduling_context,
    run_rescheduling_comparison,
)


def get_stored_rescheduling_results(config: DashboardConfig = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Load Phase 14 stored pairwise metrics, operation schedules, audit logs, and explanations."""
    summary_json = load_json_document(config.phase14_artifacts_dir / "phase14_summary.json")
    pairwise_csv = load_csv_records(config.phase14_data_dir / "pairwise_comparison_summary.csv")
    method_csv = load_csv_records(config.phase14_data_dir / "method_comparison_metrics.csv")
    ctx_csv = load_csv_records(config.phase14_data_dir / "disruption_context_operations.csv")
    trace_csv = load_csv_records(config.phase14_data_dir / "affected_operations_graph_trace.csv")
    exp_csv = load_csv_records(config.phase14_data_dir / "repair_set_expansion_log.csv")
    full_csv = load_csv_records(config.phase14_data_dir / "full_reschedule_operations.csv")
    sel_csv = load_csv_records(config.phase14_data_dir / "selective_reschedule_operations.csv")
    audit_csv = load_csv_records(config.phase14_data_dir / "operation_change_audit.csv")
    expl_csv = load_csv_records(config.phase14_data_dir / "decision_explanations.csv")
    seed_csv = load_csv_records(config.phase14_data_dir / "multi_seed_stability_summary.csv")

    return {
        "ok": pairwise_csv["ok"] and method_csv["ok"],
        "error": pairwise_csv["error"] or method_csv["error"],
        "summary": summary_json["data"] if summary_json["ok"] else None,
        "pairwise": pairwise_csv["rows"],
        "method_metrics": method_csv["rows"],
        "context_ops": ctx_csv["rows"],
        "graph_trace": trace_csv["rows"],
        "expansion_log": exp_csv["rows"],
        "full_ops": full_csv["rows"],
        "selective_ops": sel_csv["rows"],
        "change_audit": audit_csv["rows"],
        "explanations": expl_csv["rows"],
        "multi_seed": seed_csv["rows"],
    }


def run_live_rescheduling_comparison(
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
) -> Dict[str, Any]:
    """Validate event inputs and run live Phase 14 Full vs Selective rescheduling comparison."""
    r_cfg = ReschedulingConfig(
        dataset_version=config.dataset_version,
        experiment_id="LIVE_RESCHED_DASHBOARD",
        schedule_source=schedule_source,
        interruption_policy=interruption_policy,
        population_size=16,
        generations=18,
        random_seed=random_seed,
        schema_dir=config.schema_dir,
        processed_dir=config.processed_v1_dir,
        graph_json_path=config.graph_json_path,
        selected_ml_dir=config.ml_selected_dir,
        phase11_best_schedule_json=config.phase11_artifacts_dir / "best_schedules" / "best_ga_schedule.json",
        phase12_pareto_json=config.phase12_artifacts_dir / "pareto_schedules" / "pareto_front_schedules.json",
    )
    try:
        ctx = load_rescheduling_context(r_cfg)
        ok, errs = validate_disruption_form(
            event_type=event_type,
            machine_id=machine_id,
            operation_id=operation_id,
            start_time=start_time,
            duration=duration,
            severity=severity,
            policy=interruption_policy,
            seed=random_seed,
            valid_machines=set(ctx["machines"]),
            valid_operations=set(ctx["operations"]),
        )
        if not ok:
            return {"ok": False, "errors": errs}

        sched_id, algo, baseline_ops = load_baseline_schedule(r_cfg)
        spec: Dict[str, Any] = {
            "event_id": "LIVE_R01",
            "event_type": event_type,
            "start_time": float(start_time),
            "duration": float(duration),
            "severity": severity,
            "description": f"Live dashboard rescheduling trigger ({event_type}).",
        }
        if event_type == "PROCESSING_DELAY":
            spec["operation_id"] = operation_id
            planned = next((o for o in baseline_ops if o.operation_id == operation_id), None)
            spec["machine_id"] = planned.machine_id if planned else machine_id
        else:
            spec["machine_id"] = machine_id

        events = build_manual_disruptions([spec], set(ctx["machines"]), set(ctx["operations"]), r_cfg.scenario_id)
        out = run_rescheduling_comparison(
            config=r_cfg,
            events=events,
            ctx=ctx,
            baseline_schedule=(sched_id, algo, baseline_ops),
        )
        return {"ok": True, "errors": [], "result": out}
    except Exception as exc:
        return {"ok": False, "errors": [f"Live rescheduling comparison failed: {exc}"]}
