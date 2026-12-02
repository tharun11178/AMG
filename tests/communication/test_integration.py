"""End-to-end integration tests connecting real AMG-DM Phases 4-15 via CommunicationManager & FastAPI."""

from fastapi.testclient import TestClient

from src.communication.communication_manager import CommunicationManager
from src.communication.config import CommunicationConfig
from src.communication.message_models import ResponseStatus
from src.dashboard.app import create_app
from src.dashboard.config import DEFAULT_CONFIG


def test_workflow_1_dataset_to_genome(tmp_path):
    mgr = CommunicationManager(CommunicationConfig(sqlite_log_path=tmp_path / "wf1.db"))
    assert len(mgr.registry.list_modules()) == 15

    res = mgr.run_workflow_dataset_to_genome(dataset_version="v1")
    assert res["ok"] is True
    assert [e.event_type for e in res["events"]] == ["DATASET_VALIDATED", "GRAPH_CREATED"]
    assert res["responses"][-1].result["nodes"] == 60


def test_workflow_2_ml_to_scheduling_and_fallback(tmp_path):
    mgr = CommunicationManager(CommunicationConfig(sqlite_log_path=tmp_path / "wf2.db"))

    # Happy path: ML available -> ML predictions feed Scheduling
    ok_flow = mgr.run_workflow_ml_to_scheduling(algorithm="FCFS")
    assert ok_flow["ok"] is True
    assert ok_flow["fallback_used"] is False
    assert ok_flow["schedule_response"].status == ResponseStatus.SUCCESS
    assert ok_flow["schedule_response"].result["makespan"] > 0
    assert [e.event_type for e in ok_flow["events"]] == ["PREDICTION_COMPLETED", "SCHEDULE_GENERATED"]

    # Fault drill: disable ML Prediction -> Scheduling automatically uses Phase 7 fallback estimator!
    mgr.registry.set_availability("ml_prediction", False, "Simulated ML artifact outage")
    fb_flow = mgr.run_workflow_ml_to_scheduling(algorithm="FCFS")
    assert fb_flow["ok"] is True
    assert fb_flow["fallback_used"] is True
    assert fb_flow["ml_response"].status == ResponseStatus.UNAVAILABLE
    assert fb_flow["schedule_response"].status == ResponseStatus.FALLBACK
    assert fb_flow["schedule_response"].result["fallback_used"] is True
    assert fb_flow["schedule_response"].result["is_feasible"] is True


def test_workflow_3_optimization_and_validation(tmp_path):
    mgr = CommunicationManager(CommunicationConfig(sqlite_log_path=tmp_path / "wf3.db"))
    res = mgr.run_workflow_optimization(method="GA", population_size=8, generations=4, random_seed=42)
    assert res["ok"] is True
    assert res["validation_response"].result["is_feasible"] is True
    assert [e.event_type for e in res["events"]] == ["OPTIMIZATION_COMPLETED", "SCHEDULE_VALIDATED"]


def test_workflow_4_disruption_to_rescheduling(tmp_path):
    mgr = CommunicationManager(CommunicationConfig(sqlite_log_path=tmp_path / "wf4.db"))
    res = mgr.run_workflow_disruption_to_rescheduling(population_size=8, generations=4)
    assert res["ok"] is True
    assert res["rescheduling_response"].result["selective_feasible"] is True
    assert res["rescheduling_response"].result["full_feasible"] is True
    ev_types = [e.event_type for e in res["events"]]
    assert ev_types == [
        "SIMULATION_STARTED",
        "MACHINE_FAILURE_DETECTED",
        "DISRUPTION_DETECTED",
        "IMPACT_ANALYSIS_COMPLETED",
        "SCHEDULE_VALIDATED",
        "RESCHEDULING_COMPLETED",
        "SIMULATION_COMPLETED",
    ]


def test_workflow_5_dashboard_api_endpoints(tmp_path):
    mgr = CommunicationManager(CommunicationConfig(sqlite_log_path=tmp_path / "wf5.db"))
    app = create_app(DEFAULT_CONFIG, communication_manager=mgr)
    client = TestClient(app)

    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["registered_modules"] == 15

    mods = client.get("/api/modules")
    assert mods.status_code == 200
    assert len(mods.json()["modules"]) == 15

    good_req = client.post(
        "/api/communication/request",
        json={
            "source_module": "dashboard",
            "target_module": "manufacturing_genome",
            "action": "inspect_node",
            "payload": {"node_id": "OPERATION:O005-01"},
        },
    )
    assert good_req.status_code == 200
    assert good_req.json()["status"] == "SUCCESS"

    bad_req = client.post(
        "/api/communication/request",
        json={"source_module": "dashboard", "target_module": "unknown_mod", "action": "x"},
    )
    assert bad_req.status_code == 404
    assert bad_req.json()["error"]["code"] == "ERR_UNKNOWN_MODULE"

    logs = client.get("/api/communication/logs")
    assert logs.status_code == 200
    assert len(logs.json()["request_logs"]) >= 2

    evts = client.get("/api/communication/events")
    assert evts.status_code == 200
