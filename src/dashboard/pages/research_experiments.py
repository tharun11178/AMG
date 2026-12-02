"""Page 09: Consolidated Cross-Phase Research Experiments & Objective Hypothesis Evaluation."""

import html
from src.dashboard.components.charts import render_horizontal_bars_svg
from src.dashboard.components.filters import render_filter_form, render_select
from src.dashboard.components.metric_cards import render_metric_cards
from src.dashboard.components.notifications import render_alert, render_empty_state
from src.dashboard.components.tables import render_table
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.experiment_service import get_research_experiments_overview
from src.dashboard.utils.formatting import provenance_badge


def render_research_experiments_page(
    experiment_filter: str = "ALL",
    algo_filter: str = "ALL",
    config: DashboardConfig = DEFAULT_CONFIG,
) -> str:
    data = get_research_experiments_overview(config, experiment_filter=experiment_filter, algo_filter=algo_filter)
    if not data["ok"]:
        return render_empty_state("Research Experiments Unavailable", "No compatible Phase 11-14 experiment tables found.")

    hyp = data["hypothesis"]
    all_exps = [r["experiment_id"] for r in data["all_pairwise"]]
    algos = ["ALL", "FCFS", "SPT", "EDD", "PRIORITY", "GA", "NSGA-II"]

    filter_html = render_filter_form(
        "/experiments",
        [
            render_select("exp_filter", "Rescheduling Experiment ID", [("ALL", "All 8 Controlled Scenarios")] + [(e, e) for e in all_exps], experiment_filter),
            render_select("algo_filter", "Scheduling Algorithm Filter", [(a, a) for a in algos], algo_filter),
        ],
        "Filter Experiments",
    )

    verdict_tone = "success" if hyp["verdict"] == "Supported" else ("info" if "Partial" in hyp["verdict"] else "warning")
    hyp_banner = render_alert(
        verdict_tone,
        f"Central Research Hypothesis Evaluation Verdict: {hyp['verdict']}",
        f"Question: \"{hyp['research_question']}\" — Conclusion: {hyp['rationale']}",
    )

    mk_bars = render_horizontal_bars_svg(
        [(r["method"], float(r["makespan"])) for r in data["scheduling_optimization_rows"]],
        "Compatible Scheduling & Optimization Makespan (ml_selected_linear_regression, V1)",
        "min",
        color="#1e3a8a",
    )
    stab_bars = render_horizontal_bars_svg(
        [(r["experiment_id"], float(r["stability_selective"])) for r in data["rescheduling_pairwise"]],
        "Graph-Guided Selective Rescheduling Stability Index Across Disruption Scenarios",
        "",
        color="#166534",
    )

    return f"""
{hyp_banner}
<div class="card">
  <h2>Objective Hypothesis Evidence Matrix (Calculated Live From Observed Metrics) {provenance_badge("experiment")}</h2>
  {render_table(hyp["criteria"], [("dimension","Hypothesis Criterion"),("full_metric","Full Rescheduling"),("selective_metric","Graph-Guided Selective"),("outcome","Empirical Outcome"),("evidence","Evidence & Boundary Notes")])}
</div>
{filter_html}
<div class="grid-2">
  <div class="card"><h2>Scheduling Optimization Comparison {provenance_badge("optimized")}</h2>{mk_bars}</div>
  <div class="card"><h2>Selective Stability Across Disruptions {provenance_badge("experiment")}</h2>{stab_bars}</div>
</div>
<div class="card">
  <h2>Unified Scheduling &amp; Optimization Benchmark (Strict Estimator Parity: ml_selected_linear_regression)</h2>
  {render_table(data["scheduling_optimization_rows"], [("method","Method"),("estimator_domain","Duration Estimator"),("makespan","Makespan (m)"),("total_tardiness","Tardiness (m)"),("total_cost","Cost (INR)"),("total_energy","Energy (kWh)"),("utilization_pct","Util %"),("feasibility","Feasible"),("runtime_s","Runtime (s)")])}
</div>
<div class="card">
  <h2>Full vs Graph-Guided Selective Rescheduling Pairwise Experiments ({len(data['rescheduling_pairwise'])} scenarios)</h2>
  {render_table(data["rescheduling_pairwise"], [("experiment_id","Experiment"),("interruption_policy","Policy"),("makespan_no_resched_disrupted","No-Resched Mk"),("makespan_full","Full Mk"),("makespan_selective","Sel Mk"),("changed_ops_full","Full Chg"),("changed_ops_selective","Sel Chg"),("reassignments_full","Full Reass"),("reassignments_selective","Sel Reass"),("stability_full","Full SSI"),("stability_selective","Sel SSI"),("runtime_speedup_ratio","Speedup")])}
</div>
<div class="card">
  <h2>Multi-Seed Consistency Runs (Phase 14: 10 Seeded Trials)</h2>
  {render_table(data["multi_seed_rows"], [("experiment_id","Trial ID"),("base_scenario","Scenario"),("seed","Seed"),("makespan_full","Full Mk"),("makespan_selective","Sel Mk"),("changed_ops_full","Full Chg"),("changed_ops_selective","Sel Chg"),("reassignments_full","Full Reass"),("reassignments_selective","Sel Reass"),("stability_selective","Sel SSI")])}
</div>
"""
