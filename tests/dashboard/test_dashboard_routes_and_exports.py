"""FastAPI route navigation, end-to-end UI workflows, and CSV/MD/HTML/PDF export tests."""

from fastapi.testclient import TestClient

from src.dashboard.app import create_app
from src.dashboard.config import DEFAULT_CONFIG
from src.dashboard.services.ml_service import get_ml_metadata_and_defaults
from src.dashboard.services.report_service import REPORT_CATALOG, export_report_bytes

client = TestClient(create_app(DEFAULT_CONFIG))


def test_all_dashboard_get_routes_and_filters():
    assert client.get("/health").json()["status"] == "ok"

    routes = [
        "/",
        "/genome?node_type=Operation&node_id=OPERATION:O005-01",
        "/genome?order_focus=O005",
        "/ml?preset=0",
        "/scheduling?algo=FCFS&machine=ALL&order=ALL",
        "/scheduling?algo=GA&machine=M01",
        "/nsga2?solution_id=NSGA2_v1_S404_PF01&compare_id=NSGA2_v1_S404_PF14",
        "/disruptions?exp_id=EXP01_BREAKDOWN_PREEMPTIVE",
        "/rescheduling?exp_id=RESCH01_M01_BREAKDOWN_PREEMPT",
        "/explainability?exp_id=RESCH01_M01_BREAKDOWN_PREEMPT&ml_target=processing_time",
        "/experiments?exp_filter=ALL&algo_filter=ALL",
        "/reports",
    ]
    for url in routes:
        resp = client.get(url)
        assert resp.status_code == 200, f"Failed GET {url}"
        assert "AMG-DM" in resp.text
        assert "Traceback" not in resp.text


def test_ml_prediction_post_workflow_valid_and_invalid():
    preset = dict(get_ml_metadata_and_defaults(DEFAULT_CONFIG)["presets"][0])
    preset.pop("preset_label", None)

    resp_ok = client.post("/ml/predict", data={k: str(v) for k, v in preset.items()})
    assert resp_ok.status_code == 200
    assert "Predicted Processing Time" in resp_ok.text
    assert "UNAVAILABLE" in resp_ok.text

    bad = dict(preset)
    bad["quantity"] = "-99"
    resp_err = client.post("/ml/predict", data={k: str(v) for k, v in bad.items()})
    assert resp_err.status_code == 200
    assert "Input Validation / Inference Error" in resp_err.text


def test_disruption_and_rescheduling_post_workflows():
    resp_d = client.post(
        "/disruptions/run",
        data={
            "mode": "manual",
            "schedule_source": "phase11_ga",
            "event_type": "MACHINE_BREAKDOWN",
            "machine_id": "M01",
            "operation_id": "O005-01",
            "start_time": "125.0",
            "duration": "45.0",
            "severity": "HIGH",
            "interruption_policy": "PREEMPTIVE_RESUME",
            "random_seed": "42",
        },
    )
    assert resp_d.status_code == 200
    assert "Live Disruption Simulation Outcome" in resp_d.text

    resp_r = client.post(
        "/rescheduling/run",
        data={
            "schedule_source": "phase11_ga",
            "event_type": "MACHINE_BREAKDOWN",
            "machine_id": "M01",
            "operation_id": "O005-01",
            "start_time": "125.0",
            "duration": "45.0",
            "severity": "HIGH",
            "interruption_policy": "PREEMPTIVE_RESUME",
            "random_seed": "42",
        },
    )
    assert resp_r.status_code == 200
    assert "Live Full vs Graph-Guided Selective Rescheduling Result" in resp_r.text


def test_report_exports_csv_md_html_and_pdf():
    for r_key in REPORT_CATALOG:
        for fmt in ("csv", "md", "html", "pdf"):
            out = export_report_bytes(r_key, fmt, config=DEFAULT_CONFIG, save_copy=False)
            assert out["ok"] is True, f"Failed export {r_key}.{fmt}"
            assert len(out["content"]) > 20
            if fmt == "pdf":
                assert out["content"].startswith(b"%PDF-")

    resp_dl = client.get("/reports/download?report=final_research_summary&fmt=pdf")
    assert resp_dl.status_code == 200
    assert resp_dl.content.startswith(b"%PDF-")
    assert resp_dl.headers["content-type"] == "application/pdf"

    resp_bad = client.get("/reports/download?report=unknown_key&fmt=csv")
    assert resp_bad.status_code == 400
