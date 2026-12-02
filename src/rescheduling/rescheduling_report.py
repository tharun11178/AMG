"""Phase 14 Experiment Suite Runner, CSV Exporter, SVG Visualizer, & Report Generator."""

import argparse
import csv
from dataclasses import replace
import html
import json
from pathlib import Path
import statistics
from typing import Any, Dict, List, Sequence

from src.disruptions.disruption_generator import (
    build_manual_disruptions,
    generate_random_disruptions,
)
from src.rescheduling.rescheduling_config import ReschedulingConfig
from src.rescheduling.rescheduling_engine import (
    load_baseline_schedule,
    load_rescheduling_context,
    run_rescheduling_comparison,
)


def _write_csv(path: Path, rows: Sequence[Dict[str, Any]]) -> Path:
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


def _svg_grouped_bars(
    title: str,
    subtitle: str,
    categories: Sequence[str],
    series: Sequence[tuple[str, str, Sequence[float]]],
    y_label: str,
    output_path: Path,
) -> Path:
    """Render clean pure-Python SVG bar comparison chart without external native libraries."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 980, 420
    pad_l, pad_r, pad_t, pad_b = 75, 30, 70, 95
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    all_vals = [v for _, _, vals in series for v in vals]
    max_val = max(all_vals) if all_vals and max(all_vals) > 0 else 1.0
    max_val *= 1.12

    n_cats = max(1, len(categories))
    n_ser = max(1, len(series))
    group_w = plot_w / n_cats
    bar_w = min(22.0, (group_w * 0.78) / n_ser)
    group_inner_w = bar_w * n_ser

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{pad_l}" y="28" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="bold" fill="#0f172a">{html.escape(title)}</text>',
        f'<text x="{pad_l}" y="47" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#475569">{html.escape(subtitle)}</text>',
    ]

    # Grid lines
    for tick_idx in range(6):
        frac = tick_idx / 5.0
        val = max_val * frac
        y = pad_t + plot_h - frac * plot_h
        lines.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#475569">{val:.1f}</text>'
        )

    lines.append(
        f'<text x="20" y="{pad_t + plot_h / 2:.1f}" transform="rotate(-90 20,{pad_t + plot_h / 2:.1f})" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#334155">{html.escape(y_label)}</text>'
    )
    lines.append(f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#64748b" stroke-width="1.2"/>')
    lines.append(f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{w - pad_r}" y2="{pad_t + plot_h}" stroke="#64748b" stroke-width="1.2"/>')

    # Legend
    lx = w - pad_r - len(series) * 145
    for s_idx, (s_name, s_color, _) in enumerate(series):
        x0 = lx + s_idx * 145
        lines.append(f'<rect x="{x0}" y="22" width="12" height="12" fill="{s_color}" rx="2"/>')
        lines.append(f'<text x="{x0 + 17}" y="32" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#1e293b">{html.escape(s_name)}</text>')

    for c_idx, cat in enumerate(categories):
        cx_start = pad_l + c_idx * group_w + (group_w - group_inner_w) / 2.0
        for s_idx, (_, s_color, vals) in enumerate(series):
            val = float(vals[c_idx])
            bar_h = (val / max_val) * plot_h
            bx = cx_start + s_idx * bar_w
            by = pad_t + plot_h - bar_h
            lines.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w - 2:.1f}" height="{max(1.0, bar_h):.1f}" fill="{s_color}" rx="2"/>')
            lines.append(
                f'<text x="{bx + (bar_w - 2) / 2:.1f}" y="{max(pad_t + 10, by - 4):.1f}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="9" fill="#1e293b">{val:.1f}</text>'
            )
        label_x = pad_l + (c_idx + 0.5) * group_w
        lines.append(
            f'<text x="{label_x:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#0f172a">{html.escape(cat)}</text>'
        )

    lines.append("</svg>")
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def _svg_rescheduling_gantt(
    title: str,
    panels: Sequence[tuple[str, Sequence[Any], Dict[str, str]]],
    outages: Dict[str, Sequence[tuple[float, float, str]]],
    t_resched: float,
    output_path: Path,
) -> Path:
    """Render stacked Gantt panels (Baseline, Full Reschedule, Selective Reschedule) highlighting changes & outages."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    machines = ["M01", "M02", "M03", "M04"]
    max_t = max(
        [float(op.end_time) for _, ops, _ in panels for op in ops] + [450.0]
    ) * 1.05
    w = 1040
    panel_h = 165
    gap = 28
    h = 80 + len(panels) * (panel_h + gap)
    pad_l, pad_r = 75, 25
    plot_w = w - pad_l - pad_r
    order_colors = {
        "O001": "#2563eb",
        "O002": "#16a34a",
        "O003": "#d97706",
        "O004": "#7c3aed",
        "O005": "#0891b2",
    }

    def tx(val: float) -> float:
        return pad_l + (val / max_t) * plot_w

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{pad_l}" y="28" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="bold" fill="#0f172a">{html.escape(title)}</text>',
        f'<text x="{pad_l}" y="47" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" fill="#475569">Red hatched box = machine disruption outage; Dashed vertical line = t_resched ({t_resched:.1f} min); Gold border = moved/reassigned operation.</text>',
    ]

    for p_idx, (p_title, ops, status_flags) in enumerate(panels):
        top = 70 + p_idx * (panel_h + gap)
        lines.append(
            f'<text x="{pad_l}" y="{top - 7}" font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="bold" fill="#1e293b">{html.escape(p_title)}</text>'
        )
        lines.append(f'<rect x="{pad_l}" y="{top}" width="{plot_w}" height="{panel_h}" fill="#f8fafc" stroke="#cbd5e1"/>')
        row_h = panel_h / len(machines)

        for m_idx, m_id in enumerate(machines):
            ry = top + m_idx * row_h
            lines.append(f'<line x1="{pad_l}" y1="{ry:.1f}" x2="{w - pad_r}" y2="{ry:.1f}" stroke="#e2e8f0"/>')
            lines.append(
                f'<text x="{pad_l - 8}" y="{ry + row_h / 2 + 4:.1f}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="bold" fill="#334155">{m_id}</text>'
            )
            for os_t, oe_t, eid in outages.get(m_id, []):
                ox = tx(os_t)
                ow = max(2.0, tx(oe_t) - ox)
                lines.append(
                    f'<rect x="{ox:.1f}" y="{ry + 4:.1f}" width="{ow:.1f}" height="{row_h - 8:.1f}" fill="#fee2e2" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="4,2"/>'
                )

        m_index = {m: i for i, m in enumerate(machines)}
        for op in ops:
            if op.machine_id not in m_index:
                continue
            ry = top + m_index[op.machine_id] * row_h + 6
            bh = row_h - 12
            bx = tx(op.start_time)
            bw = max(2.0, tx(op.end_time) - bx)
            base_c = order_colors.get(op.order_id, "#475569")
            flag = status_flags.get(op.operation_id, "UNCHANGED")
            stroke = "#facc15" if flag in ("MOVED", "REASSIGNED") else "#0f172a"
            sw = "2.2" if flag in ("MOVED", "REASSIGNED") else "0.8"
            lines.append(
                f'<rect x="{bx:.1f}" y="{ry:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{base_c}" fill-opacity="0.88" stroke="{stroke}" stroke-width="{sw}" rx="3"/>'
            )
            if bw > 28:
                lines.append(
                    f'<text x="{bx + bw / 2:.1f}" y="{ry + bh / 2 + 3:.1f}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="9" fill="#ffffff">{html.escape(op.operation_id)}</text>'
                )

        rx = tx(t_resched)
        lines.append(f'<line x1="{rx:.1f}" y1="{top}" x2="{rx:.1f}" y2="{top + panel_h}" stroke="#b91c1c" stroke-width="1.6" stroke-dasharray="5,3"/>')

    lines.append("</svg>")
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def run_phase14_experiments(base_config: ReschedulingConfig) -> Dict[str, Any]:
    """Execute Phase 14 controlled multi-scenario & multi-seed rescheduling experiments."""
    ctx = load_rescheduling_context(base_config)
    valid_m = set(ctx["machines"].keys())
    valid_op = set(ctx["operations"].keys())

    ga_cfg = replace(base_config, schedule_source="phase11_ga")
    ga_sched_id, ga_algo, ga_ops = load_baseline_schedule(ga_cfg)
    ga_windows = {op.operation_id: (float(op.start_time), float(op.end_time), op.machine_id) for op in ga_ops}

    nsga_cfg = replace(base_config, schedule_source="phase12_pareto")
    nsga_sched_id, nsga_algo, nsga_ops = load_baseline_schedule(nsga_cfg)
    nsga_windows = {op.operation_id: (float(op.start_time), float(op.end_time), op.machine_id) for op in nsga_ops}

    manual_m01 = [
        {
            "event_id": "E101",
            "event_type": "MACHINE_BREAKDOWN",
            "machine_id": "M01",
            "start_time": 125.0,
            "duration": 45.0,
            "severity": "HIGH",
            "description": "M01 servo trip during O005-01 (t=125..170).",
        }
    ]
    manual_m04_late = [
        {
            "event_id": "E104",
            "event_type": "MACHINE_DOWNTIME",
            "machine_id": "M04",
            "start_time": 265.0,
            "duration": 55.0,
            "severity": "HIGH",
            "description": "M04 spindle chiller downtime late shift (t=265..320).",
        }
    ]
    manual_mixed = [
        {
            "event_id": "E201",
            "event_type": "MAINTENANCE",
            "machine_id": "M03",
            "start_time": 110.0,
            "duration": 40.0,
            "maintenance_type": "UNPLANNED_PM",
            "severity": "MEDIUM",
            "description": "Unplanned coolant pump PM on M03.",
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
    manual_heavy_early = [
        {
            "event_id": "E301",
            "event_type": "MACHINE_BREAKDOWN",
            "machine_id": "M02",
            "start_time": 35.0,
            "duration": 60.0,
            "severity": "CRITICAL",
            "description": "Severe M02 drive breakdown early shift (t=35..95).",
        },
        {
            "event_id": "E302",
            "event_type": "MAINTENANCE",
            "machine_id": "M03",
            "start_time": 90.0,
            "duration": 40.0,
            "maintenance_type": "UNPLANNED_PM",
            "severity": "HIGH",
            "description": "Unplanned M03 tool changer inspection (t=90..130).",
        },
    ]

    experiment_specs = [
        {
            "experiment_id": "RESCH01_M01_BREAKDOWN_PREEMPT",
            "cfg": replace(base_config, experiment_id="RESCH01_M01_BREAKDOWN_PREEMPT", schedule_source="phase11_ga", interruption_policy="PREEMPTIVE_RESUME"),
            "baseline": (ga_sched_id, ga_algo, ga_ops),
            "events": build_manual_disruptions(manual_m01, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "RESCH02_M01_BREAKDOWN_NONPREEMPT",
            "cfg": replace(base_config, experiment_id="RESCH02_M01_BREAKDOWN_NONPREEMPT", schedule_source="phase11_ga", interruption_policy="NON_PREEMPTIVE"),
            "baseline": (ga_sched_id, ga_algo, ga_ops),
            "events": build_manual_disruptions(manual_m01, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "RESCH03_M01_BREAKDOWN_RESTART",
            "cfg": replace(base_config, experiment_id="RESCH03_M01_BREAKDOWN_RESTART", schedule_source="phase11_ga", interruption_policy="RESTART"),
            "baseline": (ga_sched_id, ga_algo, ga_ops),
            "events": build_manual_disruptions(manual_m01, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "RESCH04_M04_DOWNTIME_LATE",
            "cfg": replace(base_config, experiment_id="RESCH04_M04_DOWNTIME_LATE", schedule_source="phase11_ga", interruption_policy="PREEMPTIVE_RESUME"),
            "baseline": (ga_sched_id, ga_algo, ga_ops),
            "events": build_manual_disruptions(manual_m04_late, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "RESCH05_MAINT_AND_DELAY",
            "cfg": replace(base_config, experiment_id="RESCH05_MAINT_AND_DELAY", schedule_source="phase11_ga", interruption_policy="PREEMPTIVE_RESUME"),
            "baseline": (ga_sched_id, ga_algo, ga_ops),
            "events": build_manual_disruptions(manual_mixed, valid_m, valid_op, base_config.scenario_id),
        },
        {
            "experiment_id": "RESCH06_RANDOM_S42_GA",
            "cfg": replace(base_config, experiment_id="RESCH06_RANDOM_S42_GA", schedule_source="phase11_ga", interruption_policy="PREEMPTIVE_RESUME", random_seed=42),
            "baseline": (ga_sched_id, ga_algo, ga_ops),
            "events": generate_random_disruptions(
                num_disruptions=3,
                scenario_id=base_config.scenario_id,
                candidate_machines=sorted(valid_m),
                candidate_operations=sorted(valid_op),
                start_time_range=(40.0, 260.0),
                duration_range=(25.0, 65.0),
                random_seed=42,
                operation_planned_windows=ga_windows,
            ),
        },
        {
            "experiment_id": "RESCH07_RANDOM_S101_NSGA2",
            "cfg": replace(base_config, experiment_id="RESCH07_RANDOM_S101_NSGA2", schedule_source="phase12_pareto", interruption_policy="PREEMPTIVE_RESUME", random_seed=101),
            "baseline": (nsga_sched_id, nsga_algo, nsga_ops),
            "events": generate_random_disruptions(
                num_disruptions=3,
                scenario_id=base_config.scenario_id,
                candidate_machines=sorted(valid_m),
                candidate_operations=sorted(valid_op),
                start_time_range=(40.0, 260.0),
                duration_range=(25.0, 65.0),
                random_seed=101,
                operation_planned_windows=nsga_windows,
            ),
        },
        {
            "experiment_id": "RESCH08_HEAVY_EARLY_CASCADE",
            "cfg": replace(base_config, experiment_id="RESCH08_HEAVY_EARLY_CASCADE", schedule_source="phase11_ga", interruption_policy="PREEMPTIVE_RESUME"),
            "baseline": (ga_sched_id, ga_algo, ga_ops),
            "events": build_manual_disruptions(manual_heavy_early, valid_m, valid_op, base_config.scenario_id),
        },
    ]

    context_rows: List[Dict[str, Any]] = []
    impact_trace_rows: List[Dict[str, Any]] = []
    expansion_rows: List[Dict[str, Any]] = []
    full_sched_rows: List[Dict[str, Any]] = []
    sel_sched_rows: List[Dict[str, Any]] = []
    change_audit_rows: List[Dict[str, Any]] = []
    method_metric_rows: List[Dict[str, Any]] = []
    pairwise_rows: List[Dict[str, Any]] = []
    explanation_rows: List[Dict[str, Any]] = []

    resch01_bundle: Dict[str, Any] = {}

    for spec in experiment_specs:
        eid = spec["experiment_id"]
        res = run_rescheduling_comparison(
            config=spec["cfg"],
            events=spec["events"],
            ctx=ctx,
            baseline_schedule=spec["baseline"],
        )
        if eid == "RESCH01_M01_BREAKDOWN_PREEMPT":
            resch01_bundle = res

        sel = res["selective_result"]
        full = res["full_result"]
        pairwise = res["comparison_summary"]
        pairwise_rows.append(pairwise.to_dict())
        method_metric_rows.append(res["full_metrics"].to_dict())
        method_metric_rows.append(res["selective_metrics"].to_dict())
        explanation_rows.extend(res["explanations"])

        for op_id, c_op in sorted(sel.classification.by_operation.items()):
            imp = sel.impact_report.impact_records[op_id]
            context_rows.append(
                {
                    "experiment_id": eid,
                    "operation_id": op_id,
                    "order_id": c_op.order_id,
                    "planned_machine_id": c_op.planned_machine_id,
                    "planned_start": c_op.planned_start,
                    "planned_end": c_op.planned_end,
                    "status_at_t_resched": c_op.status,
                    "movable": c_op.movable,
                    "initially_frozen": c_op.initially_frozen,
                    "elapsed_work": c_op.elapsed_work,
                    "remaining_if_same_machine": c_op.remaining_work_if_same_machine,
                    "in_final_repair_set": op_id in sel.repair_set_result.final_repair_set,
                    "retained_frozen": op_id in sel.repair_set_result.manager.frozen_ops,
                }
            )
            impact_trace_rows.append(
                {
                    "experiment_id": eid,
                    "operation_id": op_id,
                    "directly_affected": imp.directly_affected,
                    "precedence_dependent": imp.precedence_dependent,
                    "same_machine_queued": imp.same_machine_queued,
                    "graph_impact_hops": imp.graph_impact_hops if imp.graph_impact_hops is not None else -1,
                    "impact_reason": imp.impact_reason,
                    "triggering_events": ",".join(imp.triggering_events),
                    "compatible_machine_count": imp.compatible_machine_count,
                    "alternate_machines": ",".join(imp.alternate_machines),
                }
            )

        for unf in sel.repair_set_result.manager.unfreeze_history:
            expansion_rows.append(
                {
                    "experiment_id": eid,
                    "operation_id": unf.operation_id,
                    "expansion_round": unf.expansion_round,
                    "unfreeze_reason": unf.unfreeze_reason,
                    "conflicting_with": ",".join(unf.conflicting_with),
                }
            )

        for op in full.schedule.operations:
            d = op.to_detailed_dict()
            d["experiment_id"] = eid
            full_sched_rows.append(d)
        for op in sel.schedule.operations:
            d = op.to_detailed_dict()
            d["experiment_id"] = eid
            sel_sched_rows.append(d)

        for m_tag, diff in (("FULL_RESCHEDULE", res["full_diff"]), ("GRAPH_GUIDED_SELECTIVE", res["selective_diff"])):
            for rec in diff.records:
                change_audit_rows.append(
                    {
                        "experiment_id": eid,
                        "method_name": m_tag,
                        "operation_id": rec.operation_id,
                        "order_id": rec.order_id,
                        "old_machine_id": rec.old_machine_id,
                        "new_machine_id": rec.new_machine_id,
                        "old_start_time": rec.old_start_time,
                        "new_start_time": rec.new_start_time,
                        "old_end_time": rec.old_end_time,
                        "new_end_time": rec.new_end_time,
                        "start_shift": rec.start_shift,
                        "end_shift": rec.end_shift,
                        "machine_changed": rec.machine_changed,
                        "moved_operation": rec.moved_operation,
                    }
                )

    # Multi-seed stability & statistical verification on RESCH01 & RESCH06 (5 seeds)
    seed_rows: List[Dict[str, Any]] = []
    for base_spec in (experiment_specs[0], experiment_specs[5]):
        for seed in (11, 22, 33, 44, 55):
            cfg_s = replace(base_spec["cfg"], experiment_id=f"{base_spec['experiment_id']}_S{seed}", random_seed=seed)
            res_s = run_rescheduling_comparison(
                config=cfg_s,
                events=base_spec["events"],
                ctx=ctx,
                baseline_schedule=base_spec["baseline"],
            )
            pw = res_s["comparison_summary"].to_dict()
            pw["base_scenario"] = base_spec["experiment_id"]
            pw["seed"] = seed
            seed_rows.append(pw)

    # Write processed CSVs
    out_dir = base_config.processed_output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(out_dir / "disruption_context_operations.csv", context_rows)
    _write_csv(out_dir / "affected_operations_graph_trace.csv", impact_trace_rows)
    _write_csv(out_dir / "repair_set_expansion_log.csv", expansion_rows)
    _write_csv(out_dir / "full_reschedule_operations.csv", full_sched_rows)
    _write_csv(out_dir / "selective_reschedule_operations.csv", sel_sched_rows)
    _write_csv(out_dir / "operation_change_audit.csv", change_audit_rows)
    _write_csv(out_dir / "method_comparison_metrics.csv", method_metric_rows)
    _write_csv(out_dir / "pairwise_comparison_summary.csv", pairwise_rows)
    _write_csv(out_dir / "multi_seed_stability_summary.csv", seed_rows)
    _write_csv(out_dir / "decision_explanations.csv", explanation_rows)

    # Generate SVG visualizations
    art_dir = base_config.artifacts_output_dir
    plots_dir = art_dir / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    short_labels = [r["experiment_id"].replace("RESCH", "R").replace("_BREAKDOWN", "").replace("_PREEMPT", "_PR").replace("_NONPREEMPT", "_NP").replace("_RESTART", "_RS") for r in pairwise_rows]
    _svg_grouped_bars(
        title="Phase 14 Makespan Recovery Across Disruption Scenarios",
        subtitle="Lower is better (minutes). Compares Original Schedule vs No-Resched vs Full vs Graph-Guided Selective.",
        categories=short_labels,
        series=[
            ("Original", "#94a3b8", [r["makespan_original"] for r in pairwise_rows]),
            ("No-Resched", "#ef4444", [r["makespan_no_resched_disrupted"] for r in pairwise_rows]),
            ("Full Resched", "#2563eb", [r["makespan_full"] for r in pairwise_rows]),
            ("Selective (Genome)", "#16a34a", [r["makespan_selective"] for r in pairwise_rows]),
        ],
        y_label="Makespan (min)",
        output_path=plots_dir / "makespan_comparison.svg",
    )
    _svg_grouped_bars(
        title="Schedule Stability & Changed Operations: Full vs Graph-Guided Selective",
        subtitle="Fewer changed operations means lower shop-floor schedule nervousness while preserving recovery.",
        categories=short_labels,
        series=[
            ("Full Changed Ops", "#f97316", [float(r["changed_ops_full"]) for r in pairwise_rows]),
            ("Selective Changed Ops", "#0d9488", [float(r["changed_ops_selective"]) for r in pairwise_rows]),
        ],
        y_label="Changed Operations (count)",
        output_path=plots_dir / "stability_and_changes.svg",
    )

    if resch01_bundle:
        base_ops = resch01_bundle["baseline_ops"]
        full_ops = resch01_bundle["full_result"].schedule.operations
        sel_ops = resch01_bundle["selective_result"].schedule.operations
        full_flags = {
            r.operation_id: ("REASSIGNED" if r.machine_changed else ("MOVED" if r.moved_operation else "UNCHANGED"))
            for r in resch01_bundle["full_diff"].records
        }
        sel_flags = {
            r.operation_id: ("REASSIGNED" if r.machine_changed else ("MOVED" if r.moved_operation else "UNCHANGED"))
            for r in resch01_bundle["selective_diff"].records
        }
        _svg_rescheduling_gantt(
            title="RESCH01 (M01 Breakdown t=125..170, PREEMPTIVE_RESUME): Baseline vs Full vs Graph-Guided Selective",
            panels=[
                ("1. Original Pre-Disruption GA Schedule (SCH_GA_S42)", base_ops, {}),
                ("2. Traditional Full Rescheduling Baseline", full_ops, full_flags),
                ("3. Graph-Guided Selective Rescheduling (Frozen Ops Preserved)", sel_ops, sel_flags),
            ],
            outages=resch01_bundle["selective_result"].impact_report.machine_outages,
            t_resched=resch01_bundle["selective_result"].classification.rescheduling_time,
            output_path=plots_dir / "gantt_resch01_comparison.svg",
        )

    # Aggregate statistics & Markdown report
    mean_ch_red_pct = round(statistics.mean(r["changed_ops_reduction_pct"] for r in pairwise_rows), 2)
    mean_stab_full = round(statistics.mean(r["stability_full"] for r in pairwise_rows), 4)
    mean_stab_sel = round(statistics.mean(r["stability_selective"] for r in pairwise_rows), 4)
    mean_mk_full = round(statistics.mean(r["makespan_full"] for r in pairwise_rows), 2)
    mean_mk_sel = round(statistics.mean(r["makespan_selective"] for r in pairwise_rows), 2)
    mean_mk_no_res = round(statistics.mean(r["makespan_no_resched_disrupted"] for r in pairwise_rows), 2)
    mean_speedup = round(statistics.mean(r["runtime_speedup_ratio"] for r in pairwise_rows), 2)

    aggregate = {
        "experiments_run": len(pairwise_rows),
        "all_feasible_full": all(r["full_feasible"] for r in pairwise_rows),
        "all_feasible_selective": all(r["selective_feasible"] for r in pairwise_rows),
        "mean_makespan_no_resched": mean_mk_no_res,
        "mean_makespan_full": mean_mk_full,
        "mean_makespan_selective": mean_mk_sel,
        "mean_changed_ops_full": round(statistics.mean(r["changed_ops_full"] for r in pairwise_rows), 2),
        "mean_changed_ops_selective": round(statistics.mean(r["changed_ops_selective"] for r in pairwise_rows), 2),
        "mean_changed_ops_reduction_pct": mean_ch_red_pct,
        "mean_stability_full": mean_stab_full,
        "mean_stability_selective": mean_stab_sel,
        "mean_runtime_speedup": mean_speedup,
        "multi_seed_trials": len(seed_rows),
    }

    (art_dir / "phase14_summary.json").write_text(
        json.dumps({"aggregate": aggregate, "experiments": pairwise_rows, "multi_seed": seed_rows}, indent=2),
        encoding="utf-8",
    )

    md_lines = [
        "# AMG-DM Phase 14 — Graph-Guided Selective Rescheduling Report",
        "",
        "## Aggregate Experimental Findings",
        f"- Scenarios evaluated: **{aggregate['experiments_run']}** (+ **{aggregate['multi_seed_trials']}** multi-seed consistency trials)",
        f"- Feasibility: Full = `{aggregate['all_feasible_full']}`, Selective = `{aggregate['all_feasible_selective']}`",
        f"- Mean Makespan (min): No-Resched = `{mean_mk_no_res}`, Full = `{mean_mk_full}`, Selective = `{mean_mk_sel}`",
        f"- Mean Changed Operations: Full = `{aggregate['mean_changed_ops_full']}`, Selective = `{aggregate['mean_changed_ops_selective']}` (**{mean_ch_red_pct}% reduction**)",
        f"- Mean Stability Index: Full = `{mean_stab_full}`, Selective = `{mean_stab_sel}`",
        f"- Mean Runtime Speedup (Full / Selective): **{mean_speedup}x**",
        "",
        "## Pairwise Scenario Results",
        "",
        "| Experiment | No-Resched Mk | Full Mk | Sel Mk | Full Changed | Sel Changed | Chg Red% | Full Stab | Sel Stab | Frozen | Expanded | Speedup |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in pairwise_rows:
        md_lines.append(
            f"| {r['experiment_id']} | {r['makespan_no_resched_disrupted']:.2f} | {r['makespan_full']:.2f} | {r['makespan_selective']:.2f} | "
            f"{r['changed_ops_full']} | {r['changed_ops_selective']} | {r['changed_ops_reduction_pct']:.1f}% | "
            f"{r['stability_full']:.3f} | {r['stability_selective']:.3f} | {r['frozen_ops_retained']} | "
            f"{r['expanded_unfrozen_ops']} | {r['runtime_speedup_ratio']:.2f}x |"
        )
    (art_dir / "phase14_comparison_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "aggregate": aggregate,
        "pairwise": pairwise_rows,
        "multi_seed": seed_rows,
        "expansion_log": expansion_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AMG-DM Phase 14 Rescheduling Experiments.")
    parser.add_argument("--version", default="v1", help="Dataset version (default: v1)")
    args = parser.parse_args()
    cfg = ReschedulingConfig(dataset_version=args.version)
    res = run_phase14_experiments(cfg)
    print(json.dumps(res["aggregate"], indent=2))


if __name__ == "__main__":
    main()
