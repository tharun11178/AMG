# 116 — Deployment & Execution Guide (Streamlit Community Cloud & Local)

## 1. Streamlit Community Cloud Deployment (Verified Structure)
1. Ensure the following package & entrypoint files are committed to GitHub (`origin`):
   - `src/__init__.py` (declares `src` as a regular Python package)
   - `pyproject.toml` (defines `amg-dm` metadata and pytest `pythonpath = ["."]`)
   - `requirements.txt` (includes `streamlit>=1.38.0`, `fastapi>=0.135.0`, `uvicorn>=0.34.0`, `pydantic>=2.10.0`, `networkx>=3.3`, `reportlab>=4.2.0`, etc.)
   - `.streamlit/config.toml` (`headless = true`, `gatherUsageStats = false`)
   - `src/dashboard/app.py` (prepends the repository root to `sys.path` cleanly before `from src.*` imports, preventing `ModuleNotFoundError: No module named 'src'` when Streamlit runs `src/dashboard/app.py` inside a nested script directory)
2. In **Streamlit Community Cloud -> New app**:
   - **Repository**: `tharun11178/AMG`
   - **Branch**: `main` (or active deployment branch)
   - **Main file path**: `src/dashboard/app.py` (or `streamlit_app.py`)
   - **Python version**: `3.11` or `3.12+`

## 2. Local Execution Commands

### Option A — Exact Streamlit Deployment Command
```bash
pip install -r requirements.txt
streamlit run src/dashboard/app.py
```

### Option B — Full FastAPI + Communication HTTP API Server
```bash
uvicorn src.dashboard.app:app --host 127.0.0.1 --port 8501
# Endpoints: http://127.0.0.1:8501/ (Dashboard) and http://127.0.0.1:8501/api/health
```
