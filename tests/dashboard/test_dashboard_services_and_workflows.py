"""Service, integration, validation, empty-state, and path-safety tests for Phase 15."""

from dataclasses import replace
from pathlib import Path
import pytest

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.disruption_service import (
    get_stored_disruptions,
    run_live_disruption_simulation,
)
from src.dashboard.services.experiment_service import (
    evaluate_central_hypothesis,
    get_research_experiments_overview,
)
from src.dashboard.services.factory_service import get_factory_overview
from src.dashboard.services.graph_service import (
    extract_order_workflow_subgraph,
    get_genome_overview,
    inspect_genome_node,
)
from src.dashboard.services.ml_service import (
    get_ml_metadata_and_defaults,
    predict_operation_outcomes,
)
from src.dashboard.services.optimization_service import get_nsga2_analysis
from src.dashboard.services.rescheduling_service import (
    get_stored_rescheduling_results,
    run_live_rescheduling_comparison,
)
from src.dashboard.services.scheduling_service import (
    filter_schedule_operations,
    get_scheduling_overview,
)
from src.dashboard.utils.data_loader import load_csv_records, load_json_document


def test_data_integration_and_path_traversal_guard(tmp_path):
    outside = load_csv_records(Path("C:/Windows/System32/drivers/etc/hosts"))
    assert outside["ok"] is False
    assert "outside allowed directories" in outside["error"]

    missing_json = load_json_document(DEFAULT_CONFIG.graph_json_path.parent / "nonexistent.json")
    assert missing_json["ok"] is False
    assert "Missing JSON" in missing_json["error"]

    empty_cfg = replace(
        DEFAULT_CONFIG,
        processed_v1_dir=tmp_path / "missing_v1",
        graph_json_path=tmp_path / "missing_graph.json",
        phase12_data_dir=tmp_path / "missing_p12",
    )
    assert get_factory_overview(empty_cfg)["ok"] is False
    assert get_genome_overview(empty_cfg)["ok"] is False
    assert get_nsga2_analysis(empty_cfg)["ok"] is False


def test_factory_genome_scheduling_and_nsga2_services():
    fov = get_factory_overview(DEFAULT_CONFIG)
    assert fov["ok"] is True
    assert fov["kpis"]["total_machines"] == 4
    assert fov["kpis"]["total_orders"] == 5
    assert fov["kpis"]["total_operations"] == 25

    gen = get_genome_overview(DEFAULT_CONFIG)
    assert gen["ok"] is True
    assert gen["stats"]["total_nodes"] == 60
    node_info = inspect_genome_node(gen["graph"], "OPERATION:O005-01")
    assert node_info["ok"] is True
    assert len(node_info["outgoing"]) >= 3
    order_sub = extract_order_workflow_subgraph(gen["graph"], "O005")
    assert order_sub["ok"] is True
    assert len(order_sub["subgraph_nodes"]) >= 7

    sched = get_scheduling_overview(DEFAULT_CONFIG)
    assert sched["ok"] is True
    assert set(sched["algorithms"]) >= {"FCFS", "SPT", "EDD", "PRIORITY", "GA"}
    ga_m01 = filter_schedule_operations(sched["schedules_by_algo"]["GA"]["operations"], machine_filter="M01")
    assert len(ga_m01) > 0
    assert all(op["machine_id"] == "M01" for op in ga_m01)

    ns = get_nsga2_analysis(DEFAULT_CONFIG)
    assert ns["ok"] is True
    assert len(ns["solutions"]) == 14


def test_ml_validation_prediction_and_honest_quality_status():
    meta = get_ml_metadata_and_defaults(DEFAULT_CONFIG)
    assert len(meta["presets"]) >= 1
    assert meta["quality_selection_status"]["status"] == "no_reliable_model_selected"

    valid_res = predict_operation_outcomes(meta["presets"][0], config=DEFAULT_CONFIG)
    assert valid_res["ok"] is True
    pr = valid_res["predictions"]
    assert pr["predicted_processing_time_min"] > 0
    assert pr["predicted_cost_inr"] > 0
    assert pr["predicted_energy_kwh"] > 0
    assert pr["predicted_quality_label"] is None

    bad_payload = dict(meta["presets"][0])
    bad_payload["quantity"] = -5
    bad_payload["process_id"] = ""
    invalid_res = predict_operation_outcomes(bad_payload, config=DEFAULT_CONFIG)
    assert invalid_res["ok"] is False
    assert len(invalid_res["errors"]) >= 2


def test_live_disruption_rescheduling_and_hypothesis_evaluation():
    bad_sim = run_live_disruption_simulation(
        schedule_source="phase11_ga",
        event_type="MACHINE_BREAKDOWN",
        machine_id="INVALID_M99",
        operation_id="O005-01",
        start_time=-10.0,
        duration=0.0,
        severity="HIGH",
        interruption_policy="PREEMPTIVE_RESUME",
        random_seed=42,
    )
    assert bad_sim["ok"] is False

    sim = run_live_disruption_simulation(
        schedule_source="phase11_ga",
        event_type="MACHINE_BREAKDOWN",
        machine_id="M01",
        operation_id="O005-01",
        start_time=125.0,
        duration=45.0,
        severity="HIGH",
        interruption_policy="PREEMPTIVE_RESUME",
        random_seed=42,
    )
    assert sim["ok"] is True
    assert sim["impact_metrics"]["disrupted_makespan"] > sim["impact_metrics"]["original_makespan"]

    resch = run_live_rescheduling_comparison(
        schedule_source="phase11_ga",
        event_type="MACHINE_BREAKDOWN",
        machine_id="M01",
        operation_id="O005-01",
        start_time=125.0,
        duration=45.0,
        severity="HIGH",
        interruption_policy="PREEMPTIVE_RESUME",
        random_seed=42,
    )
    assert resch["ok"] is True
    pw = resch["result"]["comparison_summary"]
    assert pw.full_feasible is True
    assert pw.selective_feasible is True

    exp = get_research_experiments_overview(DEFAULT_CONFIG)
    assert exp["hypothesis"]["verdict"] in ("Supported", "Partially supported", "Not supported", "Inconclusive")
    assert len(exp["hypothesis"]["criteria"]) == 6
    assert evaluate_central_hypothesis([], "Q")["verdict"] == "Inconclusive"
