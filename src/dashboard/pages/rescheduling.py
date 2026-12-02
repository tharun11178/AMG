"""Page 07: Phase 14 Intelligent Rescheduling (Full vs Graph-Guided Selective Repair)."""

from typing import Any, Dict, Optional

from src.dashboard.components.charts import render_gantt_svg
from src.dashboard.components.filters import render_filter_form, render_select
from src.dashboard.components.metric_cards import render_metric_cards
from src.dashboard.components.notifications import render_alert, render_empty_state
from src.dashboard.components.tables import render_table
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.rescheduling_service import (
    get_stored_rescheduling_results,
    run_live_rescheduling_comparison,
)
from src.dashboard.utils.formatting import fmt_bool, fmt_num, provenance_badge


def render_rescheduling_page(
    experiment_id: str = "RESCH01_M01_BREAKDOWN_PREEMPT",
    live_form: Optional[Dict[str, Any]] = None,
    config: DashboardConfig = DEFAULT_CONFIG,
) -> str:
    live_html = ""
    if live_form is not None:
        live = run_live_rescheduling_comparison(
            schedule_source=str(live_form.get("schedule_source", "phase11_ga")),
            event_type=str(live_form.get("event_type", "MACHINE_BREAKDOWN")),
            machine_id=str(live_form.get("machine_id", "M01")),
            operation_id=str(live_form.get("operation_id", "O005-01")),
            start_time=float(live_form.get("start_time", 125.0)),
            duration=float(live_form.get("duration", 45.0)),
            severity=str(live_form.get("severity", "HIGH")),
            interruption_policy=str(live_form.get("interruption_policy", "PREEMPTIVE_RESUME")),
            random_seed=int(float(live_form.get("random_seed", 42))),
            config=config,
        )
        if not live["ok"]:
            live_html = render_alert("error", "Live Rescheduling Validation Failed", " | ".join(live["errors"]))
        else:
            out = live["result"]
            pw = out["comparison_summary"]
            sel_ops = [op.to_detailed_dict() for op in out["selective_result"].schedule.operations]
            full_ops = [op.to_detailed_dict() for op in out["full_result"].schedule.operations]
            sel_flags = {r.operation_id: ("REASSIGNED" if r.machine_changed else ("MOVED" if r.moved_operation else "")) for r in out["selective_diff"].records}
            full_flags = {r.operation_id: ("REASSIGNED" if r.machine_changed else ("MOVED" if r.moved_operation else "")) for r in out["full_diff"].records}
            live_cards = render_metric_cards(
                [
                    {"label": "Makespan: Full vs Selective", "value": f"{pw.makespan_full:.2f} vs {pw.makespan_selective:.2f} m", "sub": f"No-Resched: {pw.makespan_no_resched_disrupted:.2f} m", "tone": "info", "tag": "Recovery"},
                    {"label": "Changed Ops: Full vs Selective", "value": f"{pw.changed_ops_full} vs {pw.changed_ops_selective}", "sub": f"Reduction: {pw.changed_ops_reduction_count} ({pw.changed_ops_reduction_pct:.1f}%)", "tone": "success", "tag": "Stability"},
                    {"label": "Machine Switches", "value": f"{pw.reassignments_full} vs {pw.reassignments_selective}", "sub": f"Stability: {pw.stability_full:.3f} vs {pw.stability_selective:.3f}", "tone": "success", "tag": "Tooling"},
                    {"label": "Frozen / Expanded", "value": f"{pw.frozen_ops_retained} frozen / {pw.expanded_unfrozen_ops} exp", "sub": f"Feasible: Full={pw.full_feasible}, Sel={pw.selective_feasible}", "tone": "info", "tag": "Genome"},
                ]
            )
            ev_dicts = [e.to_dict() for e in out["phase13_no_resched"]["disruptions"]]
            live_html = f"""
<div class="card" style="border-left:4px solid #16a34a;">
  <h2>Live Full vs Graph-Guided Selective Rescheduling Result {provenance_badge("optimized", "Live Repair")}</h2>
  {live_cards}
  <div class="grid-2">
    <div>{render_gantt_svg(full_ops, "Live Full Rescheduling Gantt", outages=ev_dicts, highlight_ops=full_flags, resched_time=pw.rescheduling_time)}</div>
    <div>{render_gantt_svg(sel_ops, "Live Selective Repair Gantt (Frozen Protected)", outages=ev_dicts, highlight_ops=sel_flags, resched_time=pw.rescheduling_time)}</div>
  </div>
  <h3>Operation-Level Selective Explanations</h3>
  {render_table(out["explanations"], [("operation_id","Op"),("initial_status","Status at t"),("final_repair_role","Repair Role"),("old_machine_id","Old M"),("new_machine_id","New M"),("start_shift","Start Shift"),("explanation","Decision Explanation")])}
</div>
"""

    stored = get_stored_rescheduling_results(config)
    if not stored["ok"]:
        return live_html + render_empty_state("Stored Phase 14 Results Unavailable", stored["error"])

    exps = [r["experiment_id"] for r in stored["pairwise"]]
    if experiment_id not in exps:
        experiment_id = exps[0]

    pw = next(r for r in stored["pairwise"] if r["experiment_id"] == experiment_id)
    full_m = next((r for r in stored["method_metrics"] if r["experiment_id"] == experiment_id and r["method_name"] == "FULL_RESCHEDULE"), {})
    sel_m = next((r for r in stored["method_metrics"] if r["experiment_id"] == experiment_id and r["method_name"] == "GRAPH_GUIDED_SELECTIVE"), {})

    ctx_rows = [r for r in stored["context_ops"] if r["experiment_id"] == experiment_id]
    exp_rows = [r for r in stored["expansion_log"] if r["experiment_id"] == experiment_id]
    full_ops = [r for r in stored["full_ops"] if r["experiment_id"] == experiment_id]
    sel_ops = [r for r in stored["selective_ops"] if r["experiment_id"] == experiment_id]
    expl_rows = [r for r in stored["explanations"] if r["experiment_id"] == experiment_id]
    audit_rows = [r for r in stored["change_audit"] if r["experiment_id"] == experiment_id and r["method_name"] == "GRAPH_GUIDED_SELECTIVE"]

    sel_flags = {r["operation_id"]: ("REASSIGNED" if str(r["machine_changed"]).lower() == "true" else ("MOVED" if str(r["moved_operation"]).lower() == "true" else "")) for r in audit_rows}
    audit_full = [r for r in stored["change_audit"] if r["experiment_id"] == experiment_id and r["method_name"] == "FULL_RESCHEDULE"]
    full_flags = {r["operation_id"]: ("REASSIGNED" if str(r["machine_changed"]).lower() == "true" else ("MOVED" if str(r["moved_operation"]).lower() == "true" else "")) for r in audit_full}

    cards = [
        {"label": "Recovery Makespan", "value": f"Full {pw['makespan_full']} vs Sel {pw['makespan_selective']} m", "sub": f"No-Resched: {pw['makespan_no_resched_disrupted']} m | Orig: {pw['makespan_original']} m", "tone": "info", "tag": pw["interruption_policy"]},
        {"label": "Changed Operations", "value": f"Full {pw['changed_ops_full']} vs Sel {pw['changed_ops_selective']}", "sub": f"Reduction: {pw['changed_ops_reduction_count']} ({pw['changed_ops_reduction_pct']}%)", "tone": "success", "tag": "Nervousness"},
        {"label": "Schedule Stability Index", "value": f"Full {pw['stability_full']} vs Sel {pw['stability_selective']}", "sub": f"Reassignments: Full {pw['reassignments_full']} vs Sel {pw['reassignments_selective']}", "tone": "success", "tag": "SSI [0-1]"},
        {"label": "Selective Repair Scope", "value": f"{pw['frozen_ops_retained']} Frozen / {pw['expanded_unfrozen_ops']} Expanded", "sub": f"Runtime: Full {pw['runtime_full_s']}s vs Sel {pw['runtime_selective_s']}s ({pw['runtime_speedup_ratio']}x)", "tone": "info", "tag": "Genome BFS"},
        {"label": "Feasibility & Tardiness", "value": f"Full {fmt_bool(pw['full_feasible'])} | Sel {fmt_bool(pw['selective_feasible'])}", "sub": f"Tardiness: Full {pw['tardiness_full']}m | Sel {pw['tardiness_selective']}m", "tone": "success", "tag": "Validated"},
    ]

    comp_rows = [
        {
            "metric": "Makespan (min)", "full": full_m.get("makespan_recovered"), "selective": sel_m.get("makespan_recovered"), "notes": f"No-Resched={pw['makespan_no_resched_disrupted']}",
        },
        {"metric": "Total Tardiness (min)", "full": full_m.get("total_tardiness_recovered"), "selective": sel_m.get("total_tardiness_recovered"), "notes": "All orders met due times"},
        {"metric": "Changed Operations", "full": full_m.get("changed_operations_count"), "selective": sel_m.get("changed_operations_count"), "notes": f"Change Rate Full={full_m.get('operation_change_rate')} vs Sel={sel_m.get('operation_change_rate')}"},
        {"metric": "Machine Reassignments", "full": full_m.get("machine_reassignments_count"), "selective": sel_m.get("machine_reassignments_count"), "notes": "Avoids extra setup/fixture swaps"},
        {"metric": "Schedule Stability Index", "full": full_m.get("schedule_stability_index"), "selective": sel_m.get("schedule_stability_index"), "notes": "Higher = fewer deviations"},
        {"metric": "RMS Start Shift (min)", "full": full_m.get("rms_start_shift"), "selective": sel_m.get("rms_start_shift"), "notes": f"Mean |shift| Full={full_m.get('mean_abs_start_shift')} vs Sel={sel_m.get('mean_abs_start_shift')}"},
        {"metric": "Runtime (seconds)", "full": full_m.get("runtime_seconds"), "selective": sel_m.get("runtime_seconds"), "notes": f"Speedup={pw['runtime_speedup_ratio']}x"},
    ]

    live_form_html = f"""
<div class="card">
  <h2>Run Interactive Full vs Selective Rescheduling Experiment {provenance_badge("optimized")}</h2>
  <form method="post" action="/rescheduling/run">
    <div class="grid-3">
      <label class="filter-field"><span>Baseline Schedule</span><select name="schedule_source"><option value="phase11_ga" selected>Phase 11 GA (SCH_GA_S42)</option><option value="phase12_pareto">Phase 12 NSGA-II (PF01)</option></select></label>
      <label class="filter-field"><span>Disruption Type</span><select name="event_type"><option value="MACHINE_BREAKDOWN" selected>MACHINE_BREAKDOWN</option><option value="MACHINE_DOWNTIME">MACHINE_DOWNTIME</option><option value="MAINTENANCE">MAINTENANCE</option><option value="PROCESSING_DELAY">PROCESSING_DELAY</option></select></label>
      <label class="filter-field"><span>Machine ID</span><select name="machine_id"><option value="M01" selected>M01</option><option value="M02">M02</option><option value="M03">M03</option><option value="M04">M04</option></select></label>
      <label class="filter-field"><span>Operation ID (if Delay)</span><input type="text" name="operation_id" value="O005-01"/></label>
      <label class="filter-field"><span>Start Time (min)</span><input type="number" name="start_time" step="0.1" value="125.0"/></label>
      <label class="filter-field"><span>Duration (min)</span><input type="number" name="duration" step="0.1" value="45.0"/></label>
      <label class="filter-field"><span>Severity</span><select name="severity"><option value="HIGH" selected>HIGH</option><option value="MEDIUM">MEDIUM</option><option value="CRITICAL">CRITICAL</option></select></label>
      <label class="filter-field"><span>Interruption Policy</span><select name="interruption_policy"><option value="PREEMPTIVE_RESUME" selected>PREEMPTIVE_RESUME</option><option value="NON_PREEMPTIVE">NON_PREEMPTIVE</option><option value="RESTART">RESTART</option></select></label>
      <label class="filter-field"><span>Random Seed</span><input type="number" name="random_seed" value="42"/></label>
    </div>
    <div style="margin-top:12px;"><button class="btn-primary" type="submit">Run Full vs Graph-Guided Selective Rescheduling</button></div>
  </form>
</div>
"""

    return f"""
{live_html}
{live_form_html}
{render_filter_form("/rescheduling", [render_select("exp_id", "Inspect Stored Phase 14 Experiment", [(e, e) for e in exps], experiment_id)], "Inspect Rescheduling Run")}
{render_metric_cards(cards)}
<div class="grid-2">
  <div class="card"><h2>Full Rescheduling Gantt ({experiment_id})</h2>{render_gantt_svg(full_ops, f"Full Reschedule — Mk={pw['makespan_full']}m", highlight_ops=full_flags, resched_time=float(pw['rescheduling_time']))}</div>
  <div class="card"><h2>Selective Repair Gantt ({experiment_id})</h2>{render_gantt_svg(sel_ops, f"Selective Repair — Mk={pw['makespan_selective']}m", highlight_ops=sel_flags, resched_time=float(pw['rescheduling_time']))}</div>
</div>
<div class="grid-2">
  <div class="card"><h2>Side-by-Side Comparison Matrix</h2>{render_table(comp_rows, [("metric","Metric"),("full","Full Baseline"),("selective","Graph-Guided Selective"),("notes","Comparison Context")])}</div>
  <div class="card"><h2>Controlled Scope Expansion Unfreeze Log ({len(exp_rows)} entries)</h2>{render_table(exp_rows, [("operation_id","Unfrozen Op"),("expansion_round","Round"),("unfreeze_reason","Trigger Reason"),("conflicting_with","Conflicted With")], empty_title="Zero Unfreezes Needed", empty_message="No frozen operations collided with the initial repair set.")}</div>
</div>
<div class="card">
  <h2>Operation Classification &amp; Decision Audit ({len(expl_rows)} operations) {provenance_badge("experiment")}</h2>
  {render_table(expl_rows, [("operation_id","Op"),("initial_status","Status at t"),("final_repair_role","Final Role"),("graph_impact_hops","Hops"),("old_machine_id","Old M"),("new_machine_id","New M"),("old_start_time","Old Start"),("new_start_time","New Start"),("explanation","Actual Audit Explanation")])}
</div>
"""
