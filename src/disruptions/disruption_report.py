"""Phase 13 Disruption Experiment Runner, CSV Exporter, & Markdown Report Generator."""

import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path
from typing import Any, Dict, List

from src.disruptions.disruption_config import DisruptionConfig
from src.disruptions.disruption_engine import simulate_normal_vs_disrupted
from src.disruptions.disruption_event import DisruptionEvent
from src.disruptions.disruption_generator import (
    build_manual_disruptions,
    generate_random_disruptions,
)
from src.disruptions.disruption_scheduler import load_schedule_for_disruption
from src.manufacturing_genome.graph_loader import load_cleaned_datasets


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


def _validate_disrupted_execution(
    records: List[Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
    predecessors: Dict[str, set],
) -> Dict[str, Any]:
    """Verify simulation invariants: completeness, non-overlap, precedence, & release times."""
    errors: List[str] = []
    by_op = {r["operation_id"]: r for r in records}
    by_machine: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        if r["execution_status"] != "COMPLETED":
            errors.append(f"Incomplete op {r['operation_id']}")
        s = float(r["actual_start"])
        e = float(r["actual_completion"])
        if e < s:
            errors.append(f"Invalid interval {r['operation_id']}: {s}..{e}")
        rel = float(orders[r["order_id"]]["release_time"])
        if s + 1e-4 < rel:
            errors.append(f"Release violation {r['operation_id']}: {s} < {rel}")
        for p in predecessors.get(r["operation_id"], set()):
            if float(by_op[p]["actual_completion"]) - 1e-4 > s:
                errors.append(f"Precedence violation {p}->{r['operation_id']}")
        by_machine.setdefault(r["assigned_machine_id"], []).append(r)

    for m_id, m_ops in by_machine.items():
        m_ops.sort(key=lambda x: (float(x["actual_start"]), float(x["actual_completion"])))
        for a, b in zip(m_ops, m_ops[1:]):
            if float(a["actual_completion"]) - 1e-4 > float(b["actual_start"]):
                errors.append(f"Machine overlap on {m_id}: {a['operation_id']} & {b['operation_id']}")

    return {"valid": len(errors) == 0, "error_count": len(errors), "errors": errors}


def run_phase13_experiments(base_config: DisruptionConfig) -> Dict[str, Any]:
    """Execute standard disruption scenarios & policy comparisons on Phase 11 & Phase 12 schedules."""
    datasets = load_cleaned_datasets(
        processed_dir=base_config.processed_dir,
        schema_dir=base_config.schema_dir,
    )
    machines = {str(r["machine_id"]): r for r in datasets["machines"]}
    orders = {str(r["order_id"]): r for r in datasets["orders"]}
    operations = {str(r["operation_id"]): r for r in datasets["operations"]}
    edges = [(str(r["predecessor_operation_id"]), str(r["successor_operation_id"])) for r in datasets["operation_precedence"]]
    compat_sets: Dict[str, set] = {}
    for row in datasets["operation_machine_compatibility"]:
        if row["compatible"]:
            compat_sets.setdefault(str(row["operation_id"]), set()).add(str(row["machine_id"]))

    ga_sched_id, ga_algo, ga_ops = load_schedule_for_disruption(replace(base_config, schedule_source="phase11_ga"))
    ga_planned_windows = {op.operation_id: (float(op.start_time), float(op.end_time), op.machine_id) for op in ga_ops}

    nsga_cfg = replace(base_config, schedule_source="phase12_pareto")
    nsga_sched_id, nsga_algo, nsga_ops = load_schedule_for_disruption(nsga_cfg)

    valid_m = set(machines.keys())
    valid_op = set(operations.keys())

    # Define reproducible experiment suite:
    # EXP1-3: Manual M01 active breakdown at t=125 (duration=45m) testing all 3 policies on Phase 11 GA
    # EXP4: Maintenance + Processing Delay combined scenario on Phase 11 GA (PREEMPTIVE_RESUME)
    # EXP5: Seeded Synthetic Random multi-disruption (seed=42) on Phase 11 GA
    # EXP6: Seeded Synthetic Random multi-disruption (seed=101) on Phase 12 NSGA-II Fastest PF01
    manual_m01_spec = [
        {
            "event_id": "E101",
            "event_type": "MACHINE_BREAKDOWN",
            "machine_id": "M01",
            "start_time": 125.0,
            "duration": 45.0,
            "severity": "HIGH",
            "description": "Simulated M01 CNC Milling servo trip while executing O005-01 (start=120.0).",
        }
    ]
    manual_mixed_spec = [
        {
            "event_id": "E201",
            "event_type": "MAINTENANCE",
            "machine_id": "M03",
            "start_time": 110.0,
            "duration": 40.0,
            "maintenance_type": "UNPLANNED_PM",
            "severity": "MEDIUM",
            "description": "Unplanned coolant pump maintenance on M03.",
        },
        {
            "event_id": "E202",
            "event_type": "PROCESSING_DELAY",
            "operation_id": "O001-02",
            "machine_id": "M02",
            "start_time": 24.23,
            "duration": 22.0,
            "severity": "MEDIUM",
            "description": "Hard alloy billet machining slowdown (+22 min) on O001-02.",
        },
    ]

    scenarios = [
        {
            "experiment_id": "EXP01_BREAKDOWN_PREEMPTIVE",
            "cfg": replace(base_config, experiment_id="EXP01_BREAKDOWN_PREEMPTIVE", schedule_source="phase11_ga", interruption_policy="PREEMPTIVE_RESUME"),
            "sched_id": ga_sched_id,
            "algo": ga_algo,
            "ops": ga_ops,
            "events": build_manual_disruptions(manual_m01_spec, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "EXP02_BREAKDOWN_NON_PREEMPTIVE",
            "cfg": replace(base_config, experiment_id="EXP02_BREAKDOWN_NON_PREEMPTIVE", schedule_source="phase11_ga", interruption_policy="NON_PREEMPTIVE"),
            "sched_id": ga_sched_id,
            "algo": ga_algo,
            "ops": ga_ops,
            "events": build_manual_disruptions(manual_m01_spec, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "EXP03_BREAKDOWN_RESTART",
            "cfg": replace(base_config, experiment_id="EXP03_BREAKDOWN_RESTART", schedule_source="phase11_ga", interruption_policy="RESTART"),
            "sched_id": ga_sched_id,
            "algo": ga_algo,
            "ops": ga_ops,
            "events": build_manual_disruptions(manual_m01_spec, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "EXP04_MAINT_AND_DELAY",
            "cfg": replace(base_config, experiment_id="EXP04_MAINT_AND_DELAY", schedule_source="phase11_ga", interruption_policy="PREEMPTIVE_RESUME"),
            "sched_id": ga_sched_id,
            "algo": ga_algo,
            "ops": ga_ops,
            "events": build_manual_disruptions(manual_mixed_spec, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "EXP05_SYNTHETIC_RANDOM_S42_GA",
            "cfg": replace(base_config, experiment_id="EXP05_SYNTHETIC_RANDOM_S42_GA", schedule_source="phase11_ga", interruption_policy="PREEMPTIVE_RESUME", random_seed=42),
            "sched_id": ga_sched_id,
            "algo": ga_algo,
            "ops": ga_ops,
            "events": generate_random_disruptions(
                num_disruptions=3,
                scenario_id=base_config.scenario_id,
                candidate_machines=sorted(valid_m),
                candidate_operations=sorted(valid_op),
                start_time_range=(40.0, 260.0),
                duration_range=(25.0, 65.0),
                random_seed=42,
                operation_planned_windows=ga_planned_windows,
            ),
        },
        {
            "experiment_id": "EXP06_SYNTHETIC_RANDOM_S101_NSGA2",
            "cfg": replace(base_config, experiment_id="EXP06_SYNTHETIC_RANDOM_S101_NSGA2", schedule_source="phase12_pareto", interruption_policy="PREEMPTIVE_RESUME", random_seed=101),
            "sched_id": nsga_sched_id,
            "algo": nsga_algo,
            "ops": nsga_ops,
            "events": generate_random_disruptions(
                num_disruptions=3,
                scenario_id=base_config.scenario_id,
                candidate_machines=sorted(valid_m),
                candidate_operations=sorted(valid_op),
                start_time_range=(40.0, 260.0),
                duration_range=(25.0, 65.0),
                random_seed=101,
            ),
        },
    ]

    all_events_rows: List[Dict[str, Any]] = []
    scenario_rows: List[Dict[str, Any]] = []
    sim_log_rows: List[Dict[str, Any]] = []
    exec_rows: List[Dict[str, Any]] = []
    machine_hist_rows: List[Dict[str, Any]] = []
    affected_op_rows: List[Dict[str, Any]] = []
    affected_ord_rows: List[Dict[str, Any]] = []
    impact_rows: List[Dict[str, Any]] = []
    comparison_rows: List[Dict[str, Any]] = []
    validation_summary: List[Dict[str, Any]] = []

    for sc in scenarios:
        eid = sc["experiment_id"]
        cfg = sc["cfg"]
        res = simulate_normal_vs_disrupted(
            experiment_id=eid,
            schedule_id=sc["sched_id"],
            scenario_id=cfg.scenario_id,
            algorithm=sc["algo"],
            scheduled_operations=sc["ops"],
            machines=machines,
            orders=orders,
            operations=operations,
            precedence_edges=edges,
            compatibility_sets=compat_sets,
            disruptions=sc["events"],
            config=cfg,
        )

        v_check = _validate_disrupted_execution(
            res["disrupted_result"]["execution_records"],
            orders=orders,
            predecessors=res["disrupted_result"]["factory_state"].predecessors,
        )
        validation_summary.append({"experiment_id": eid, **v_check})
        if not v_check["valid"]:
            raise RuntimeError(f"Disrupted execution failed invariant check on {eid}: {v_check['errors']}")

        for ev in res["disruptions"]:
            all_events_rows.append({"experiment_id": eid, **ev.to_dict()})

        scenario_rows.append(
            {
                "experiment_id": eid,
                "scenario_id": cfg.scenario_id,
                "schedule_id": sc["sched_id"],
                "schedule_source": cfg.schedule_source,
                "interruption_policy": cfg.interruption_policy,
                "num_disruptions": len(res["disruptions"]),
                "event_types": ",".join(e.event_type for e in res["disruptions"]),
                "random_seed": cfg.random_seed,
            }
        )
        for lg in res["disrupted_result"]["logs"]:
            sim_log_rows.append({"experiment_id": eid, **lg})
        for er in res["disrupted_result"]["execution_records"]:
            exec_rows.append({"experiment_id": eid, **er})
        for mh in res["disrupted_result"]["machine_state_history"]:
            machine_hist_rows.append({"experiment_id": eid, **mh})
        for ao in res["affected_operations"]:
            affected_op_rows.append({"experiment_id": eid, **ao})
        for aord in res["affected_orders"]:
            affected_ord_rows.append({"experiment_id": eid, **aord})

        imp = res["impact_metrics"]
        impact_rows.append(imp)
        comparison_rows.append(
            {
                "experiment_id": eid,
                "schedule_id": sc["sched_id"],
                "interruption_policy": cfg.interruption_policy,
                "original_makespan": imp["original_makespan"],
                "disrupted_makespan": imp["disrupted_makespan"],
                "makespan_delta": imp["makespan_increase"],
                "original_tardiness": imp["original_total_tardiness"],
                "disrupted_tardiness": imp["disrupted_total_tardiness"],
                "tardiness_delta": imp["tardiness_increase"],
                "affected_ops": imp["affected_operations_count"],
                "direct_ops": imp["directly_affected_operations_count"],
                "indirect_ops": imp["indirectly_affected_operations_count"],
                "delayed_orders": imp["delayed_orders_count"],
                "downtime_min": imp["total_machine_downtime"],
                "recovery_min": imp["total_recovery_time"],
                "cost_delta_inr": imp["cost_increase_inr"],
                "energy_delta_kwh": imp["energy_increase_kwh"],
            }
        )

    proc_dir = base_config.processed_output_dir
    rep_dir = base_config.report_output_dir
    proc_dir.mkdir(parents=True, exist_ok=True)
    rep_dir.mkdir(parents=True, exist_ok=True)

    exported_csvs = {
        "disruption_events": _write_csv(proc_dir / "disruption_events.csv", all_events_rows),
        "disruption_scenarios": _write_csv(proc_dir / "disruption_scenarios.csv", scenario_rows),
        "disrupted_simulation_events": _write_csv(proc_dir / "disrupted_simulation_events.csv", sim_log_rows),
        "disrupted_operation_execution": _write_csv(proc_dir / "disrupted_operation_execution.csv", exec_rows),
        "disrupted_machine_state_history": _write_csv(proc_dir / "disrupted_machine_state_history.csv", machine_hist_rows),
        "affected_operations": _write_csv(proc_dir / "affected_operations.csv", affected_op_rows),
        "affected_orders": _write_csv(proc_dir / "affected_orders.csv", affected_ord_rows),
        "disruption_impact_metrics": _write_csv(proc_dir / "disruption_impact_metrics.csv", impact_rows),
        "original_vs_disrupted_comparison": _write_csv(proc_dir / "original_vs_disrupted_comparison.csv", comparison_rows),
    }

    # Generate 4 Markdown reports under data/reports/disruptions/phase13/
    _write_markdown_reports(rep_dir, scenario_rows, comparison_rows, all_events_rows, validation_summary, impact_rows)

    return {
        "scenarios": scenario_rows,
        "comparison": comparison_rows,
        "impact_metrics": impact_rows,
        "validation_summary": validation_summary,
        "exported_csvs": exported_csvs,
    }


def _write_markdown_reports(
    rep_dir: Path,
    scenario_rows: List[Dict[str, Any]],
    comparison_rows: List[Dict[str, Any]],
    event_rows: List[Dict[str, Any]],
    validation_summary: List[Dict[str, Any]],
    impact_rows: List[Dict[str, Any]],
) -> None:
    sum_lines = [
        "# Phase 13 Disruption Experiment Summary",
        "",
        "All experiments run over **synthetic V1 factory data** reusing Phase 8 discrete-event execution semantics without repairing the baseline schedule (rescheduling is reserved for Phase 14).",
        "",
        "## Generated Disruption Scenarios",
        "",
        "| Experiment ID | Schedule | Source | Policy | Events | Seed | Types |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | :--- |",
    ]
    for s in scenario_rows:
        sum_lines.append(
            f"| `{s['experiment_id']}` | `{s['schedule_id']}` | `{s['schedule_source']}` | `{s['interruption_policy']}` | {s['num_disruptions']} | {s['random_seed']} | `{s['event_types']}` |"
        )
    (rep_dir / "disruption_summary.md").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    imp_lines = [
        "# Phase 13 Normal vs Disrupted Impact Report",
        "",
        "| Experiment ID | Policy | Orig MS | Disr MS | MS +Δ | Disr Tard | Direct Ops | Indirect Ops | Delayed Orders | Downtime+Maint | Recovery | Cost +Δ (INR) | Energy +Δ (kWh) |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for im in impact_rows:
        down_tot = round(im["total_machine_downtime"] + im["total_maintenance_time"], 2)
        imp_lines.append(
            f"| `{im['experiment_id']}` | `{im['interruption_policy']}` | {im['original_makespan']} | {im['disrupted_makespan']} | +{im['makespan_increase']} | {im['disrupted_total_tardiness']} | {im['directly_affected_operations_count']} | {im['indirectly_affected_operations_count']} | {im['delayed_orders_count']} | {down_tot} | {im['total_recovery_time']} | +{im['cost_increase_inr']} | +{im['energy_increase_kwh']} |"
        )
    (rep_dir / "disruption_impact_report.md").write_text("\n".join(imp_lines) + "\n", encoding="utf-8")

    cmp_lines = [
        "# Phase 13 Interruption Policy & Scenario Comparison",
        "",
        "Compares `PREEMPTIVE_RESUME`, `NON_PREEMPTIVE`, and `RESTART` under identical `M01` breakdown at `t=125.0` min (`45.0` min outage), plus mixed maintenance/delay and multi-disruption random runs.",
        "",
        "| Experiment ID | Makespan Δ | Tardiness Δ | Total Affected Ops | Newly Tardy Orders | Cost Δ (INR) | Energy Δ (kWh) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for im in impact_rows:
        cmp_lines.append(
            f"| `{im['experiment_id']}` | +{im['makespan_increase']} ({im['makespan_increase_pct']}%) | +{im['tardiness_increase']} | {im['affected_operations_count']}/25 | {im['newly_tardy_orders']} | +{im['cost_increase_inr']} | +{im['energy_increase_kwh']} |"
        )
    (rep_dir / "scenario_comparison.md").write_text("\n".join(cmp_lines) + "\n", encoding="utf-8")

    val_lines = [
        "# Phase 13 Simulation Validation Report",
        "",
        "Verifies execution completeness, release-time bounds, precedence edges, and single-machine capacity non-overlap across all disrupted runs.",
        "",
        "| Experiment ID | Valid | Errors |",
        "| :--- | :---: | ---: |",
    ]
    for v in validation_summary:
        val_lines.append(f"| `{v['experiment_id']}` | {v['valid']} | {v['error_count']} |")
    (rep_dir / "validation_report.md").write_text("\n".join(val_lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AMG-DM Phase 13 Disruption Experiments.")
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()
    cfg = DisruptionConfig(dataset_version=args.version)
    out = run_phase13_experiments(cfg)
    print(json.dumps({"comparison": out["comparison"], "validation": out["validation_summary"]}, indent=2))


if __name__ == "__main__":
    main()
