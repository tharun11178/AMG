"""Unified AMG-DM Phase 15 Dashboard Application (Streamlit Cloud & FastAPI Dual-Compatible Entry)."""

from pathlib import Path
import sys

# Fix for Streamlit Community Cloud & direct script execution (`streamlit run src/dashboard/app.py`):
# Running a nested script places `src/dashboard/` at `sys.path[0]`, omitting the repository root
# that contains the top-level `src` package. Ensure repo root is on `sys.path` before `src.*` imports.
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import os
from typing import Optional

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
import uvicorn

from src.communication.api import create_communication_router, get_communication_manager
from src.communication.communication_manager import CommunicationManager
from src.dashboard.components.layout import render_page_shell
from src.dashboard.components.notifications import render_alert
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.navigation import NAV_BY_SLUG
from src.dashboard.pages.disruptions import render_disruptions_page
from src.dashboard.pages.explainability import render_explainability_page
from src.dashboard.pages.factory_overview import render_factory_overview_page
from src.dashboard.pages.manufacturing_genome import render_manufacturing_genome_page
from src.dashboard.pages.ml_predictions import render_ml_predictions_page
from src.dashboard.pages.nsga2_analysis import render_nsga2_page
from src.dashboard.pages.reports import render_reports_page
from src.dashboard.pages.rescheduling import render_rescheduling_page
from src.dashboard.pages.research_experiments import render_research_experiments_page
from src.dashboard.pages.scheduling import render_scheduling_page
from src.dashboard.services.report_service import export_report_bytes


def create_app(
    config: DashboardConfig = DEFAULT_CONFIG,
    communication_manager: Optional[CommunicationManager] = None,
) -> FastAPI:
    """Create the AMG-DM FastAPI web dashboard application bound cleanly to config & Communication Layer."""
    app = FastAPI(
        title="AMG-DM — Adaptive Manufacturing Genome Dashboard",
        version="15.1.0",
        docs_url="/api/docs",
    )
    app.state.config = config
    comm_mgr = communication_manager if communication_manager is not None else get_communication_manager()
    app.state.communication_manager = comm_mgr
    app.include_router(create_communication_router(comm_mgr))

    @app.get("/health")
    def health() -> JSONResponse:
        return JSONResponse({"status": "ok", "dataset_version": config.dataset_version, "phase": 15})

    @app.get("/", response_class=HTMLResponse)
    def page_overview() -> str:
        body = render_factory_overview_page(config=config)
        return render_page_shell(NAV_BY_SLUG["overview"], body, provenance_kind="historical")

    @app.get("/genome", response_class=HTMLResponse)
    def page_genome(
        node_type: str = Query("ALL"),
        node_id: str = Query("OPERATION:O005-01"),
        rel: str = Query("ALL"),
        order_focus: str = Query("NONE"),
    ) -> str:
        body = render_manufacturing_genome_page(
            node_type_filter=node_type,
            selected_node=node_id,
            rel_filter=rel,
            order_focus=order_focus,
            config=config,
        )
        return render_page_shell(NAV_BY_SLUG["genome"], body, provenance_kind="historical")

    @app.get("/ml", response_class=HTMLResponse)
    def page_ml(preset: int = Query(0)) -> str:
        body = render_ml_predictions_page(submitted_form=None, preset_idx=preset, config=config)
        return render_page_shell(NAV_BY_SLUG["ml"], body, provenance_kind="predicted")

    @app.post("/ml/predict", response_class=HTMLResponse)
    async def page_ml_predict(request: Request) -> str:
        form_data = dict(await request.form())
        comm_mgr.dispatch_dashboard_request("ml_prediction", "predict", {"features": form_data})
        body = render_ml_predictions_page(submitted_form=form_data, config=config)
        return render_page_shell(NAV_BY_SLUG["ml"], body, provenance_kind="predicted")

    @app.get("/scheduling", response_class=HTMLResponse)
    def page_scheduling(
        algo: str = Query("GA"),
        machine: str = Query("ALL"),
        order: str = Query("ALL"),
        status: str = Query("ALL"),
    ) -> str:
        body = render_scheduling_page(algorithm=algo, machine=machine, order=order, status=status, config=config)
        return render_page_shell(NAV_BY_SLUG["scheduling"], body, provenance_kind="optimized")

    @app.get("/nsga2", response_class=HTMLResponse)
    def page_nsga2(
        solution_id: str = Query("NSGA2_v1_S404_PF01"),
        compare_id: str = Query("NSGA2_v1_S404_PF14"),
    ) -> str:
        body = render_nsga2_page(solution_id=solution_id, compare_id=compare_id, config=config)
        return render_page_shell(NAV_BY_SLUG["nsga2"], body, provenance_kind="optimized")

    @app.get("/disruptions", response_class=HTMLResponse)
    def page_disruptions(exp_id: str = Query("EXP01_BREAKDOWN_PREEMPTIVE")) -> str:
        body = render_disruptions_page(experiment_id=exp_id, live_form=None, config=config)
        return render_page_shell(NAV_BY_SLUG["disruptions"], body, provenance_kind="simulated")

    @app.post("/disruptions/run", response_class=HTMLResponse)
    async def page_disruptions_run(request: Request) -> str:
        form_data = dict(await request.form())
        body = render_disruptions_page(live_form=form_data, config=config)
        return render_page_shell(NAV_BY_SLUG["disruptions"], body, provenance_kind="simulated")

    @app.get("/rescheduling", response_class=HTMLResponse)
    def page_rescheduling(exp_id: str = Query("RESCH01_M01_BREAKDOWN_PREEMPT")) -> str:
        body = render_rescheduling_page(experiment_id=exp_id, live_form=None, config=config)
        return render_page_shell(NAV_BY_SLUG["rescheduling"], body, provenance_kind="optimized")

    @app.post("/rescheduling/run", response_class=HTMLResponse)
    async def page_rescheduling_run(request: Request) -> str:
        form_data = dict(await request.form())
        body = render_rescheduling_page(live_form=form_data, config=config)
        return render_page_shell(NAV_BY_SLUG["rescheduling"], body, provenance_kind="optimized")

    @app.get("/explainability", response_class=HTMLResponse)
    def page_explainability(
        exp_id: str = Query("RESCH01_M01_BREAKDOWN_PREEMPT"),
        ml_target: str = Query("processing_time"),
    ) -> str:
        body = render_explainability_page(resch_exp_id=exp_id, ml_target=ml_target, config=config)
        return render_page_shell(NAV_BY_SLUG["explainability"], body, provenance_kind="experiment")

    @app.get("/experiments", response_class=HTMLResponse)
    def page_experiments(
        exp_filter: str = Query("ALL"),
        algo_filter: str = Query("ALL"),
    ) -> str:
        body = render_research_experiments_page(experiment_filter=exp_filter, algo_filter=algo_filter, config=config)
        return render_page_shell(NAV_BY_SLUG["experiments"], body, provenance_kind="experiment")

    @app.get("/reports", response_class=HTMLResponse)
    def page_reports() -> str:
        body = render_reports_page(config=config)
        return render_page_shell(NAV_BY_SLUG["reports"], body, provenance_kind="experiment")

    @app.get("/reports/download")
    def download_report(report: str = Query(...), fmt: str = Query("csv")) -> Response:
        out = export_report_bytes(report_key=report, fmt=fmt, config=config, save_copy=False)
        if not out["ok"]:
            err_html = render_page_shell(
                NAV_BY_SLUG["reports"],
                render_alert("error", "Report Generation Error", str(out.get("error", "Export failed."))),
                provenance_kind="experiment",
            )
            return HTMLResponse(content=err_html, status_code=400)
        return Response(
            content=out["content"],
            media_type=out["media_type"],
            headers={"Content-Disposition": f'attachment; filename="{out["filename"]}"'},
        )

    return app


app = create_app(DEFAULT_CONFIG)


def _running_inside_streamlit() -> bool:
    """Detect active `streamlit run` runtime cleanly without warning during ASGI/pytest imports."""
    try:
        if "streamlit" not in sys.modules:
            return False
        import streamlit as st

        return bool(st.runtime.exists())
    except Exception:
        return False


def main() -> None:
    host = os.getenv("AMGDM_HOST", "127.0.0.1")
    port = int(os.getenv("AMGDM_PORT", "8501"))
    uvicorn.run("src.dashboard.app:app", host=host, port=port, reload=False)


if _running_inside_streamlit():
    from src.dashboard.streamlit_ui import render_streamlit_dashboard

    render_streamlit_dashboard()
elif __name__ == "__main__":
    main()
