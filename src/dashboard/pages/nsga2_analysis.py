"""Page 05: Phase 12 NSGA-II Multi-Objective Pareto Front Explorer."""

from src.dashboard.components.charts import render_gantt_svg, render_pareto_scatter_svg
from src.dashboard.components.filters import render_filter_form, render_select
from src.dashboard.components.metric_cards import render_metric_cards
from src.dashboard.components.notifications import render_alert, render_empty_state
from src.dashboard.components.tables import render_table
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.optimization_service import get_nsga2_analysis
from src.dashboard.utils.formatting import fmt_bool, fmt_num, provenance_badge


def render_nsga2_page(
    solution_id: str = "NSGA2_v1_S404_PF01",
    compare_id: str = "NSGA2_v1_S404_PF14",
    config: DashboardConfig = DEFAULT_CONFIG,
) -> str:
    data = get_nsga2_analysis(config)
    if not data["ok"]:
        return render_empty_state("NSGA-II Pareto Solutions Unavailable", data["error"])

    sols = data["solutions"]
    sol_map = {s["solution_id"]: s for s in sols}
    if solution_id not in sol_map:
        solution_id = sols[0]["solution_id"]
    if compare_id not in sol_map:
        compare_id = sols[-1]["solution_id"]

    sel = sol_map[solution_id]
    cmp_sol = sol_map[compare_id]
    summary = data.get("summary") or {}

    cards = [
        {"label": "Selected Solution", "value": sel["solution_id"], "sub": f"Rank: {sel['rank']} | Crowding: {sel['crowding_distance']}", "tone": "info", "tag": "Pareto Front"},
        {"label": "Makespan", "value": fmt_num(sel["makespan"], 2, "min"), "sub": f"vs {compare_id}: {sel['makespan'] - cmp_sol['makespan']:+.2f} min", "tone": "info", "tag": "Obj 1"},
        {"label": "Total Cost", "value": fmt_num(sel["total_cost"], 2, "INR"), "sub": f"vs {compare_id}: {sel['total_cost'] - cmp_sol['total_cost']:+.2f} INR", "tone": "success", "tag": "Obj 3"},
        {"label": "Total Energy", "value": fmt_num(sel["total_energy"], 3, "kWh"), "sub": f"vs {compare_id}: {sel['total_energy'] - cmp_sol['total_energy']:+.3f} kWh", "tone": "success", "tag": "Obj 4"},
        {"label": "Tardiness / Feasible", "value": f"{fmt_num(sel['total_tardiness'], 1, 'm')} | {fmt_bool(sel['feasibility'])}", "sub": f"Mean HV (5 seeds): {fmt_num(summary.get('mean_hypervolume_norm'), 4)}", "tone": "success", "tag": "Obj 2"},
    ]

    opts = [(s["solution_id"], f"{s['solution_id']} (Mk={s['makespan']:.1f}m, Cost={s['total_cost']:.0f}, kWh={s['total_energy']:.2f})") for s in sols]
    filter_html = render_filter_form(
        "/nsga2",
        [
            render_select("solution_id", "Primary Inspect Solution", opts, solution_id),
            render_select("compare_id", "Trade-Off Comparison Solution", opts, compare_id),
        ],
        "Compare Pareto Solutions",
    )

    p1 = render_pareto_scatter_svg(sols, "makespan", "total_cost", "Makespan (min)", "Total Cost (INR)", solution_id, "Makespan vs Total Cost")
    p2 = render_pareto_scatter_svg(sols, "makespan", "total_energy", "Makespan (min)", "Energy (kWh)", solution_id, "Makespan vs Total Energy")
    p3 = render_pareto_scatter_svg(sols, "makespan", "total_tardiness", "Makespan (min)", "Tardiness (min)", solution_id, "Makespan vs Total Tardiness")
    p4 = render_pareto_scatter_svg(sols, "total_cost", "total_energy", "Total Cost (INR)", "Energy (kWh)", solution_id, "Cost vs Energy")

    sel_ops = data["schedules_by_solution_id"].get(solution_id, [])
    gantt_svg = render_gantt_svg(sel_ops, title=f"Selected Pareto Schedule {solution_id} Timeline")

    return f"""
{render_alert("info", "Multi-Objective Trade-Off Principle", data["tradeoff_disclaimer"])}
{render_metric_cards(cards)}
{filter_html}
<div class="grid-2">
  <div class="card">{p1}</div>
  <div class="card">{p2}</div>
  <div class="card">{p3}</div>
  <div class="card">{p4}</div>
</div>
<div class="card">
  <h2>Selected Pareto Schedule Timeline ({solution_id}) {provenance_badge("optimized")}</h2>
  {gantt_svg}
</div>
<div class="card">
  <h2>Non-Dominated Pareto Solutions ({len(sols)} Trade-Offs)</h2>
  {render_table(sols, [("solution_id","Solution"),("makespan","Makespan (m)"),("total_tardiness","Tardiness (m)"),("total_cost","Cost (INR)"),("total_energy","Energy (kWh)"),("machine_utilization_pct","Util %"),("feasibility","Feasible"),("crowding_distance","Crowding Dist")])}
</div>
"""
