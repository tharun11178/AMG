# 116 — Deployment & Execution Guide

## 1. Local Execution (Recommended Verified Flow)
1. Clone/open repository root: `Amg demo`.
2. Ensure Python `3.10+` (`Python 3.14.6` tested cleanly).
3. Install dependencies from `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
4. Optionally copy `.env.example` to `.env` to override `AMGDM_HOST` / `AMGDM_PORT`.
5. Launch the unified Phase 15 dashboard locally:
   ```bash
   python -m src.dashboard.app
   # or directly:
   uvicorn src.dashboard.app:app --host 127.0.0.1 --port 8501
   ```
6. Open `http://127.0.0.1:8501/` in Chrome/Edge/Firefox.

## 2. Optional Pipeline Regeneration Commands
If regenerating upstream datasets/experiments before launching the dashboard:
- Phase 11 GA: `python -m src.optimization.optimization_report --version v1`
- Phase 12 NSGA-II: `python -m src.optimization.nsga2_report --version v1`
- Phase 13 Disruptions: `python -m src.disruptions.disruption_report --version v1`
- Phase 14 Rescheduling: `python -m src.rescheduling.rescheduling_report --version v1`

## 3. Cloud Hosting Readiness Note
- AMG-DM is **locally tested and verified** (`127.0.0.1:8501`). It has NOT been deployed to an external cloud host in this academic phase.
- Because the app runs as a self-contained single-process ASGI server (`uvicorn src.dashboard.app:app`), it can be deployed directly to Render, Railway, Fly.io, or Docker containers (`--host 0.0.0.0 --port $PORT`) without external database daemons or Node/React builds.
- Keep `AMGDM_HOST=127.0.0.1` for local demos; configure HTTPS reverse proxying if ever exposed publicly.
