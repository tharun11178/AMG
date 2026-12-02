"""Page 01: Manufacturing Factory Overview."""

from typing import Any, Dict

from src.dashboard.components.charts import render_horizontal_bars_svg
from src.dashboard.components.metric_cards import render_metric_cards
from src.dashboard.components.notifications import render_alert, render_empty_state
from src.dashboard.components.tables import render_table
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.factory_service import get_factory_overview
from src.dashboard.utils.formatting import fmt_num, provenance_badge


def render_factory_overview_page(config: DashboardConfig = DEFAULT_CONFIG) -> str:
    data = get_factory_overview(config)
    if not data["ok"]:
        return render_empty_state("Factory Dataset Unavailable", data["error"])

    k = data["kpis"]
    cards = [
        {"label": "Total Machines", "value": k["total_machines"], "sub": f"Avail: {k['available_machines']} | Busy: {k['busy_machines']} | Off: {k['offline_machines']}", "tone": "info", "tag": "Generated"},
        {"label": "Total Orders", "value": k["total_orders"], "sub": f"Completed: {k['completed_orders']} | Pending: {k['pending_orders']}", "tone": "info", "tag": "Generated"},
        {"label": "Total Operations", "value": k["total_operations"], "sub": f"Products: {k['total_products']} synthetic SKUs", "tone": "info", "tag": "Generated"},
        {"label": "Best GA Makespan", "value": fmt_num(k["current_schedule_makespan"], 2, "min"), "sub": f"Total Tardiness: {fmt_num(k['current_schedule_tardiness'], 2, 'min')}", "tone": "success", "tag": "Optimized"},
        {"label": "Machine Utilization", "value": fmt_num(k["machine_utilization_pct"], 2, "%"), "sub": f"Phase 8 FCFS Sim Makespan: {fmt_num(k['sim_fcfs_makespan'], 2, 'min')}", "tone": "success", "tag": "Optimized"},
        {"label": "Disruptions Tracked", "value": f"{k['simulated_disruption_events_p13']} sim", "sub": f"Historical V1 Machine Events: {k['historical_machine_events']}", "tone": "warning", "tag": "Simulated"},
    ]

    util_items = [
        (f"{m['machine_id']} ({m['machine_type']})", float(m["planned_utilization_pct_ga"] or 0.0))
        for m in data["machines"]
    ]
    util_svg = render_horizontal_bars_svg(util_items, "GA Planned Machine Utilization Breakdown (SCH_GA_S42)", "%")

    machine_cols = [
        ("machine_id", "Machine"),
        ("machine_name", "Name"),
        ("machine_type", "Type"),
        ("speed_factor", "Speed"),
        ("hourly_cost", "Cost (INR/hr)"),
        ("power_kw", "Power (kW)"),
        ("status", "Status"),
        ("planned_ops_ga", "GA Ops"),
        ("planned_utilization_pct_ga", "GA Util %"),
    ]
    order_cols = [
        ("order_id", "Order"),
        ("product_id", "Product"),
        ("quantity", "Qty"),
        ("release_time", "Release (m)"),
        ("due_time", "Due (m)"),
        ("priority", "Priority"),
        ("order_status", "Status"),
    ]

    val_banner = ""
    if data["validation_summary"]:
        post = data["validation_summary"].get("post_cleaning", {})
        val_banner = render_alert(
            "success",
            "Phase 5 Cleaned Data Integrity Verified",
            f"Post-cleaning checks passed: missing={post.get('missing_required_errors')}, "
            f"duplicates={post.get('duplicate_issues')}, invalid_fks={post.get('invalid_fks')}, "
            f"manufacturing_issues={post.get('manufacturing_issues')}. All entities below represent synthetic benchmark data.",
        )

    return f"""
{val_banner}
{render_metric_cards(cards)}
<div class="grid-2">
  <div class="card">
    <h2>Machine Fleet &amp; Bottleneck Load {provenance_badge("optimized")}</h2>
    {util_svg}
  </div>
  <div class="card">
    <h2>Phase 8 Baseline Simulation Metrics {provenance_badge("simulated")}</h2>
    {render_table(data["simulation_metrics"], [("simulation_id","Sim ID"),("algorithm","Algo"),("makespan","Makespan (m)"),("total_tardiness","Tardiness (m)"),("average_machine_utilization_pct","Util %"),("mean_waiting_time","Mean Wait (m)")])}
  </div>
</div>
<div class="card">
  <h2>Machines Inventory {provenance_badge("historical")}</h2>
  {render_table(data["machines"], machine_cols)}
</div>
<div class="card">
  <h2>Customer Orders Backlog {provenance_badge("historical")}</h2>
  {render_table(data["orders"], order_cols)}
</div>
"""
