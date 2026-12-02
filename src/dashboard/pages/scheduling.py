"""Page 04: Baseline Heuristic & Genetic Algorithm Scheduling Explorer."""

from typing import Optional

from src.dashboard.components.charts import render_gantt_svg, render_horizontal_bars_svg
from src.dashboard.components.filters import render_filter_form, render_select
from src.dashboard.components.metric_cards import render_metric_cards
from src.dashboard.components.notifications import render_alert, render_empty_state
from src.dashboard.components.tables import render_table
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.scheduling_service import (
    filter_schedule_operations,
    get_scheduling_overview,
)
from src.dashboard.utils.formatting import fmt_bool, fmt_num, provenance_badge


def render_scheduling_page(
    algorithm: str = "GA",
    machine: str = "ALL",
    order: str = "ALL",
    status: str = "ALL",
    config: DashboardConfig = DEFAULT_CONFIG,
) -> str:
    data = get_scheduling_overview(config)
    if not data["ok"]:
        return render_empty_state("Schedules Unavailable", data["error"])

    algos = data["algorithms"]
    if algorithm not in data["schedules_by_algo"]:
        algorithm = algos[0]

    sched = data["schedules_by_algo"][algorithm]
    all_ops = sched["operations"]
    filtered_ops = filter_schedule_operations(all_ops, machine_filter=machine, order_filter=order, status_filter=status)

    machines = sorted({str(op["machine_id"]) for op in all_ops})
    orders = sorted({str(op["order_id"]) for op in all_ops})
    statuses = sorted({str(op.get("assignment_status", "PLANNED")) for op in all_ops})

    cards = [
        {"label": "Selected Algorithm", "value": sched["algorithm"], "sub": f"Schedule ID: {sched['schedule_id']}", "tone": "info", "tag": sched["estimation_source"][:22]},
        {"label": "Makespan", "value": fmt_num(sched["makespan"], 2, "min"), "sub": f"Tardy Orders: {sched['tardy_orders']}", "tone": "success", "tag": "Time"},
        {"label": "Total Tardiness", "value": fmt_num(sched["total_tardiness"], 2, "min"), "sub": f"Feasibility: {fmt_bool(sched['feasibility'])}", "tone": "success" if sched["total_tardiness"] == 0 else "warning", "tag": "Due Dates"},
        {"label": "Machine Utilization", "value": fmt_num(sched["machine_utilization_pct"], 2, "%"), "sub": f"Cost: {fmt_num(sched['total_cost'], 2, 'INR')} | Energy: {fmt_num(sched['total_energy'], 2, 'kWh')}", "tone": "info", "tag": "Efficiency"},
    ]

    filter_html = render_filter_form(
        "/scheduling",
        [
            render_select("algo", "Algorithm", [(a, a) for a in algos], algorithm),
            render_select("machine", "Machine", [("ALL", "All Machines")] + [(m, m) for m in machines], machine),
            render_select("order", "Order", [("ALL", "All Orders")] + [(o, o) for o in orders], order),
            render_select("status", "Op Status", [("ALL", "All Statuses")] + [(s, s) for s in statuses], status),
        ],
        "Filter Schedule",
    )

    gantt_svg = render_gantt_svg(filtered_ops, title=f"{algorithm} Schedule Gantt ({sched['schedule_id']} — {len(filtered_ops)} operations shown)")

    comp_bars = render_horizontal_bars_svg(
        [(r["algorithm"], float(r["makespan"])) for r in data["ml_aligned_comparison"]],
        "Makespan Comparison Under Unified ml_selected Estimator (Phase 11)",
        "min",
        color="#1e3a8a",
    )

    op_cols = [
        ("operation_id", "Operation"),
        ("order_id", "Order"),
        ("machine_id", "Machine"),
        ("start_time", "Start (m)"),
        ("end_time", "End (m)"),
        ("processing_time", "Proc (m)"),
        ("setup_time", "Setup (m)"),
        ("assignment_status", "Status"),
        ("estimation_source", "Estimator"),
    ]

    return f"""
{render_alert("info", "Estimator Separation Notice", "Phase 7 heuristics (FCFS, SPT, EDD, PRIORITY) below inspect stored Phase 7 schedules (observed/fallback estimator), while Phase 11 GA and the bar comparison use ml_selected_linear_regression for apples-to-apples ML evaluation.")}
{render_metric_cards(cards)}
{filter_html}
<div class="card">
  <h2>Interactive Gantt Chart — {algorithm} {provenance_badge(sched["provenance"])}</h2>
  {gantt_svg}
</div>
<div class="grid-2">
  <div class="card">
    <h2>Aligned Makespan Comparison (Phase 11 + Baselines) {provenance_badge("experiment")}</h2>
    {comp_bars}
  </div>
  <div class="card">
    <h2>ML-Aligned Comparison Metrics Table</h2>
    {render_table(data["ml_aligned_comparison"], [("algorithm", "Algorithm"), ("makespan", "Makespan"), ("total_tardiness", "Tardiness"), ("machine_utilization_pct", "Util %"), ("total_cost", "Cost"), ("total_energy", "Energy"), ("feasibility", "Feasible")])}
  </div>
</div>
<div class="card">
  <h2>Filtered Schedule Operations ({len(filtered_ops)} rows)</h2>
  {render_table(filtered_ops, op_cols)}
</div>
"""
