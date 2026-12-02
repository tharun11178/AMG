# 11 — Technology Stack

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 2 — System Architecture & Data Schema  
> **Document Purpose:** Document the planned technology stack, why each tool is chosen, when it enters the roadmap, whether it is mandatory or optional, viable alternatives, and why AMG-DM follows a Python-first design.

> [!NOTE]
> No packages or tools are installed during Phase 2. Dependencies will be installed incrementally only when their corresponding implementation phases begin.

---

## 1. Why a Python-First Architecture?

Keeping the entire AMG-DM codebase **Python-first** provides major advantages for a student-led research project:

1. **Single Language Across All Layers:** Data cleaning, graph modeling (`NetworkX`), machine learning (`scikit-learn`, `xgboost`), optimization (`pymoo`), simulation, testing (`pytest`), and the dashboard (`streamlit`) all run natively in Python—eliminating multi-language glue code, REST microservices, or Docker orchestration overhead.
2. **Rich Scientific & AI Ecosystem:** Python is the standard language for ML and operations research prototyping, with mature documentation and debugging tools.
3. **Incremental Development:** Each module (`src/data/`, `src/genome/`, `src/scheduling/`, etc.) can be written, imported, and unit-tested independently phase by phase.
4. **Reproducibility:** Virtual environments (`venv` / `requirements.txt`) and explicit random seeds keep experiments portable across machines.

---

## 2. Technology Stack Matrix

| Technology | Role in AMG-DM | Phase(s) Used | Mandatory / Optional | Why Selected | Alternatives |
|---|---|---|---|---|---|
| **Python (`3.10+`)** | Primary programming language | All (Phases 3–15) | **Mandatory** | Unified ecosystem for data, ML, graphs, optimization, simulation, and UI; beginner-friendly. | Julia, Java, C++ |
| **Pandas** | Tabular dataset loading, cleaning, joining, KPI summaries | Phases 4–5, 9–10, 13–15 | **Mandatory** | Fast CSV/SQLite tabular manipulation and easy feature-table assembly. | Polars, built-in `csv` |
| **NumPy** | Numerical arrays, vectorized math, seeded RNG | Phases 4, 7–14 | **Mandatory** | Standard foundation for ML, GA/NSGA-II arrays, and reproducible `Generator` seeds. | Python `math` / `random` |
| **SQLite (`sqlite3`)** | Relational persistence for factory data, schedules, runs, results | Phases 3–15 | **Mandatory** | Built into Python standard library; zero server setup; enforces PKs/FKs in a single portable `.db` file. | PostgreSQL, DuckDB, plain CSV files |
| **NetworkX** | In-memory Manufacturing Genome graph & traversal | Phases 6, 10, 14 | **Mandatory** | Pure Python graph library ideal for dependency paths, multi-hop neighborhoods, and small-to-medium FJSP graphs. | Neo4j, `igraph`, `rustworkx` |
| **Scikit-learn** | Baseline ML models, preprocessing pipelines, CV, evaluation metrics | Phases 9–10 | **Mandatory** | Standardized `fit`/`predict` API, train/test splitting, pipelines, and MAE/RMSE/$R^2$/F1 metrics. | Statsmodels, PyTorch |
| **XGBoost** | Gradient-boosted tree models for non-linear outcome prediction | Phases 9–10 | **Optional (Recommended)** | Strong tabular prediction accuracy for time/cost/energy/quality risk compared with linear baselines. | LightGBM, Random Forest (`sklearn`) |
| **Custom Genetic Algorithm** | Single-objective schedule optimization | Phase 11 | **Mandatory** | Writing a clean custom GA teaches chromosome encoding (operation sequence + machine selection) and constraint repair directly. | `DEAP`, `PyGAD` |
| **`pymoo`** | Multi-objective **NSGA-II** optimization | Phase 12 | **Optional (Recommended)** | Mature, well-documented Python framework for NSGA-II, Pareto fronts, and hypervolume evaluation. | Custom NSGA-II, `DEAP` |
| **Pytest** | Automated unit and integration testing | Phases 4–15 | **Mandatory** | Clean test assertions for schema checks, Schedule Validator constraints, and reproducibility tests. | `unittest` (stdlib) |
| **Plotly** | Interactive Gantt charts, Pareto plots, comparison visuals | Phases 14–15 | **Mandatory** | Interactive hover tooltips and zoomable timelines that embed directly inside Streamlit. | Matplotlib, Seaborn, Altair |
| **Streamlit** | Interactive web dashboard for exploration and explainability | Phase 15 | **Mandatory** | Turns Python scripts into a clean multi-page research dashboard with minimal frontend boilerplate. | Dash, Gradio, FastAPI + React |
| **Git** | Local version control across phases | All Phases | **Mandatory** | Tracks every change cleanly and allows safe experimentation on branches. | Mercurial |
| **GitHub** | Remote repository backup and project showcase | All Phases | **Optional (Recommended)** | Hosts code, documentation, and commit history for academic review and collaboration. | GitLab, Bitbucket |

---

## 3. Notes on Optional & Deferred Tools

- **Why not Neo4j initially?** Neo4j requires running a separate graph database server and maintaining Cypher sync logic alongside SQLite. `NetworkX` integrates seamlessly in Python memory for Phase 6–14 scales.
- **Why not FastAPI + React initially?** Building a separate web backend and JavaScript frontend would double development effort unrelated to the manufacturing research question. `Streamlit` + `Plotly` keeps Phase 15 focused on explainability and experimental insights.
- **Why `XGBoost` and `pymoo` are marked Optional (Recommended):** If environment/installation constraints arise on any machine, `scikit-learn`'s `HistGradientBoostingRegressor` / `RandomForestRegressor` and a custom NSGA-II implementation can serve as pure-Python/sklearn fallbacks without blocking the roadmap.
