# 110 — Final Dashboard Architecture (Phase 15)

## 1. Architectural Separation
The `src/dashboard/` application implements a clean 5-layer monolithic Python architecture:
1. **`config.py` & `navigation.py`**: Verified Phase 1–14 paths, data-provenance badges (`Generated Data`, `ML Prediction`, `Simulated Execution`, `Optimized Schedule`, `Experiment Output`), path allow-lists, and 10-page route registry.
2. **`utils/`**: Safe path-restricted CSV/JSON loaders (`data_loader.py`), formatting/badges (`formatting.py`), strict form & disruption validation (`validation.py`), and immutable artifact LRU caching (`caching.py`).
3. **`services/`**: Nine thin domain facades (`factory_service`, `graph_service`, `ml_service`, `scheduling_service`, `optimization_service`, `disruption_service`, `rescheduling_service`, `experiment_service`, `report_service`) calling existing Phase 4–14 modules directly without duplicating business logic.
4. **`components/` & `pages/`**: Accessible HTML5 + pure-Python interactive SVG visualizers (Gantt charts, focused Genome layered graphs, Pareto trade-off scatter plots, bar charts), metric cards, filters, alerts, and 10 page renderers.
5. **`app.py`**: Single-process **FastAPI + Uvicorn** server-rendered web dashboard exposing GET/POST workflows and multi-format export routes (`CSV`, `MD`, `HTML`, and `ReportLab PDF`).

## 2. Technology Adaptation Note
In this Python 3.14 Windows environment, `streamlit`, `plotly`, and `scikit-learn` are not installed, and native `pandas` `.pyd` DLLs trigger Windows Application Control blocks. Implementing interactive SSR HTML/SVG + `ReportLab` + `NetworkX` directly on the verified `FastAPI + Uvicorn` stack delivers every interactive requirement reproducibly with zero external JavaScript frameworks or separate backend services.
