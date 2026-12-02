"""Page 06: Phase 13 Disruption Management & Live Breakdown Simulation."""

import html
from typing import Any, Dict, List, Optional

from src.dashboard.components.charts import render_gantt_svg, render_horizontal_bars_svg
from src.dashboard.components.filters import render_filter_form, render_select
from src.dashboard.components.metric_cards import render_metric_cards
from src.dashboard.components.notifications import render_alert, render_empty_state
from src.dashboard.components.tables import render_table
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.disruption_service import (
    get_stored_disruptions,
    run_live_disruption_simulation,
)
from src.dashboard.utils.formatting import fmt_num, provenance_badge


def render_disruptions_page(
    experiment_id: str = "EXP01_BREAKDOWN_PREEMPTIVE",
    live_form: Optional[Dict[str, Any]] = None,
    config: DashboardConfig = DEFAULT_CONFIG,
) -> str:
    stored = get_stored_disruptions(config)
    live_html = ""

    if live_form is not None:
        mode = str(live_form.get("mode", "manual"))
        sim_out = run_live_disruption_simulation(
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
            mode=mode,
        )
        if not sim_out["ok"]:
            live_html = render_alert("error", "Invalid Disruption Configuration", " | ".join(sim_out["errors"]))
        else:
            imp = sim_out["impact_metrics"]
            disr_ops = [
                {
                    "operation_id": r["operation_id"],
                    "order_id": r["order_id"],
                    "machine_id": r["assigned_machine_id"],
                    "start_time": r["actual_start"],
                    "end_time": r["actual_completion"],
                }
                for r in sim_out["disrupted_records"]
            ]
            aff_flags = {
                r["operation_id"]: ("AFFECTED" if r["impact_type"] != "UNAFFECTED" else "")
                for r in sim_out["affected_operations"]
            }
            live_cards = render_metric_cards(
                [
                    {"label": "Schedule Executed", "value": sim_out["schedule_id"], "sub": f"Mode: {sim_out['mode']}", "tone": "info", "tag": "Live Sim"},
                    {"label": "Original -> Disrupted Makespan", "value": f"{imp['original_makespan']:.2f} -> {imp['disrupted_makespan']:.2f} m", "sub": f"+{imp['makespan_increase']:.2f} min (+{imp['makespan_increase_pct']:.1f}%)", "tone": "danger", "tag": "Impact"},
                    {"label": "Additional Tardiness", "value": fmt_num(imp["tardiness_increase"], 2, "min"), "sub": f"Affected Ops: {imp['affected_operations_count']} ({imp['directly_affected_operations_count']} direct)", "tone": "warning", "tag": "Due Dates"},
                    {"label": "Downtime / Recovery", "value": f"{imp['total_machine_downtime'] + imp['total_maintenance_time']:.1f}m / {imp['total_recovery_time']:.1f}m", "sub": f"Delayed Orders: {imp['delayed_orders_count']}", "tone": "danger", "tag": "Outage"},
                ]
            )
            live_gantt = render_gantt_svg(
                disr_ops,
                title=f"Live Disrupted Execution Timeline ({sim_out['schedule_id']})",
                outages=sim_out["events"],
                highlight_ops=aff_flags,
            )
            live_html = f"""
<div class="card" style="border-left:4px solid #dc2626;">
  <h2>Live Disruption Simulation Outcome {provenance_badge("simulated", "Generated Scenario")}</h2>
  {live_cards}
  {live_gantt}
  <h3>Affected Operations ({len(sim_out["affected_operations"])} tracked)</h3>
  {render_table([r for r in sim_out["affected_operations"] if r["impact_type"] != "UNAFFECTED"], [("operation_id","Op"),("order_id","Order"),("planned_machine_id","Machine"),("impact_type","Impact"),("delay_duration","Delay (m)"),("root_cause_event_ids","Trigger")], empty_title="Zero Delays", empty_message="No operations were delayed by this event.")}
</div>
"""

    if not stored["ok"]:
        return live_html + render_empty_state("Stored Phase 13 Scenarios Unavailable", stored["error"])

    exps = [r["experiment_id"] for r in stored["impact_metrics"]]
    if experiment_id not in exps:
        experiment_id = exps[0]

    sel_imp = next(r for r in stored["impact_metrics"] if r["experiment_id"] == experiment_id)
    sel_events = [r for r in stored["events"] if r["experiment_id"] == experiment_id]
    sel_aff_ops = [r for r in stored["affected_operations"] if r["experiment_id"] == experiment_id and r["impact_type"] != "UNAFFECTED"]
    sel_aff_orders = [r for r in stored["affected_orders"] if r["experiment_id"] == experiment_id]

    cards = [
        {"label": "Original Makespan", "value": fmt_num(sel_imp["original_makespan"], 2, "min"), "sub": f"Schedule: {sel_imp['schedule_id']}", "tone": "info", "tag": "Baseline"},
        {"label": "Disrupted Makespan", "value": fmt_num(sel_imp["disrupted_makespan"], 2, "min"), "sub": f"+{sel_imp['makespan_increase']} m (+{sel_imp['makespan_increase_pct']}%)", "tone": "danger", "tag": sel_imp["interruption_policy"]},
        {"label": "Additional Tardiness", "value": fmt_num(sel_imp["tardiness_increase"], 2, "min"), "sub": f"Delayed Orders: {sel_imp['delayed_orders_count']}", "tone": "warning", "tag": "Lateness"},
        {"label": "Affected Operations", "value": f"{sel_imp['affected_operations_count']} ({sel_imp['directly_affected_operations_count']} direct)", "sub": f"Downtime+PM: {float(sel_imp['total_machine_downtime']) + float(sel_imp['total_maintenance_time']):.1f} min", "tone": "warning", "tag": "Cascade"},
    ]

    bar_svg = render_horizontal_bars_svg(
        [(r["experiment_id"], float(r["makespan_increase"])) for r in stored["impact_metrics"]],
        "Makespan Delay Added Across Stored Phase 13 Scenarios",
        "min",
        color="#dc2626",
    )

    sim_form = """
<div class="card">
  <h2>Configure &amp; Run Live Disruption Simulation {provenance}</h2>
  <p class="subtitle">Executes Phase 13 discrete-event engine cleanly without modifying saved baseline CSVs.</p>
  <form method="post" action="/disruptions/run">
    <div class="grid-3">
      <label class="filter-field"><span>Scenario Source</span>
        <select name="mode">
          <option value="manual" selected>Manual Configured Event</option>
          <option value="synthetic_random">Seeded Synthetic Random Suite</option>
        </select>
      </label>
      <label class="filter-field"><span>Schedule Source</span>
        <select name="schedule_source">
          <option value="phase11_ga" selected>Phase 11 Best GA (SCH_GA_S42)</option>
          <option value="phase12_pareto">Phase 12 NSGA-II (PF01)</option>
          <option value="phase7_fcfs">Phase 7 FCFS Baseline</option>
        </select>
      </label>
      <label class="filter-field"><span>Disruption Type</span>
        <select name="event_type">
          <option value="MACHINE_BREAKDOWN" selected>MACHINE_BREAKDOWN</option>
          <option value="MACHINE_DOWNTIME">MACHINE_DOWNTIME</option>
          <option value="MAINTENANCE">MAINTENANCE</option>
          <option value="PROCESSING_DELAY">PROCESSING_DELAY</option>
        </select>
      </label>
      <label class="filter-field"><span>Machine (for Machine Outages)</span>
        <select name="machine_id"><option value="M01" selected>M01</option><option value="M02">M02</option><option value="M03">M03</option><option value="M04">M04</option></select>
      </label>
      <label class="filter-field"><span>Operation ID (for Delay)</span>
        <input type="text" name="operation_id" value="O005-01"/>
      </label>
      <label class="filter-field"><span>Start Time (min)</span>
        <input type="number" name="start_time" step="0.1" min="0" max="2000" value="125.0"/>
      </label>
      <label class="filter-field"><span>Duration (min)</span>
        <input type="number" name="duration" step="0.1" min="1" max="600" value="45.0"/>
      </label>
      <label class="filter-field"><span>Severity</span>
        <select name="severity"><option value="HIGH" selected>HIGH</option><option value="LOW">LOW</option><option value="MEDIUM">MEDIUM</option><option value="CRITICAL">CRITICAL</option></select>
      </label>
      <label class="filter-field"><span>Interruption Policy</span>
        <select name="interruption_policy"><option value="PREEMPTIVE_RESUME" selected>PREEMPTIVE_RESUME</option><option value="NON_PREEMPTIVE">NON_PREEMPTIVE</option><option value="RESTART">RESTART</option></select>
      </label>
      <label class="filter-field"><span>Random Seed</span>
        <input type="number" name="random_seed" min="0" max="999999" value="42"/>
      </label>
    </div>
    <div style="margin-top:12px;">
      <button class="btn-primary" type="submit">Run Phase 13 Disruption Simulation</button>
    </div>
  </form>
</div>
""".format(provenance=provenance_badge("simulated"))

    return f"""
{render_alert("info", "Synthetic vs Historical Events", "Phase 13 scenarios below simulate synthetic breakdowns and operational delays on SCH_GA_S42 / NSGA2_v1_S404_PF01; they are distinct from V1 historical machine_events.")}
{live_html}
{sim_form}
{render_filter_form("/disruptions", [render_select("exp_id", "Stored Phase 13 Scenario", [(e, e) for e in exps], experiment_id)], "Inspect Scenario")}
{render_metric_cards(cards)}
<div class="grid-2">
  <div class="card"><h2>Disruption Event Spec</h2>{render_table(sel_events, [("event_id","ID"),("event_type","Type"),("machine_id","Machine"),("operation_id","Op"),("event_start_time","Start (m)"),("event_duration","Dur (m)"),("recovery_time","Recovery (m)"),("generation_method","Source")])}</div>
  <div class="card"><h2>Makespan Impact Across Scenarios</h2>{bar_svg}</div>
</div>
<div class="grid-2">
  <div class="card"><h2>Delayed Operations ({len(sel_aff_ops)})</h2>{render_table(sel_aff_ops, [("operation_id","Op"),("order_id","Order"),("planned_machine_id","Machine"),("impact_type","Impact"),("delay_duration","Delay (m)"),("root_cause_event_ids","Root Event")])}</div>
  <div class="card"><h2>Order Impact Summary</h2>{render_table(sel_aff_orders, [("order_id","Order"),("planned_completion","Plan End"),("disrupted_completion","Disr End"),("completion_delay","Delay (m)"),("disrupted_tardiness","Tardiness"),("order_affected","Affected")])}</div>
</div>
"""
