# 12 — Project Directory Structure

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 2 — System Architecture & Data Schema  
> **Document Purpose:** Define the proposed modular folder hierarchy for future implementation phases and explain the exact responsibility of every directory.

> [!NOTE]
> In Phase 2, we are **documenting** this directory blueprint rather than scaffolding empty code folders or placeholder scripts. Folders will be created incrementally as their corresponding phases begin.  
> *(Note on root folder: Currently, project files reside directly under the workspace root `Amg demo/`. Whether to keep the workspace root as `AMG-DM` or nest under an `AMG-DM/` subfolder is listed in the open decisions for project owner confirmation.)*

---

## 1. Proposed Modular Folder Tree

```text
AMG-DM/
├── config/                     # Factory definitions, solver hyperparameters, scenario configs (YAML/JSON)
├── data/                       # All dataset lifecycle stages (clearly separated by provenance)
│   ├── raw/                    # Original/external unmodified input files (if any)
│   ├── generated/              # Synthetic datasets produced by dataset_generator/
│   ├── processed/              # Cleaned/validated data and SQLite database file(s)
│   ├── benchmarks/             # Standard external FJSP benchmark instances (kept separate from synthetic)
│   └── schemas/                # JSON Schema / validation rule definitions
├── dataset_generator/          # Standalone synthetic factory & observation generator (Phase 4)
├── src/                        # Core modular Python application & research engine
│   ├── data/                   # Data Ingestion, Data Validation & SQLite Repository helpers
│   ├── genome/                 # Manufacturing Genome (NetworkX) builder & graph query API
│   ├── prediction/             # ML feature assembly, model training, evaluation & inference
│   ├── scheduling/             # Constructive baseline schedulers & independent Schedule Validator
│   ├── optimization/           # Single-objective GA & multi-objective NSGA-II solvers
│   ├── simulation/             # Discrete Factory Simulation & Disruption Engine
│   ├── rescheduling/           # Graph-based Impact Analysis & Selective/Full Rescheduling
│   ├── evaluation/             # KPI calculators, schedule stability metrics & experiment analytics
│   └── visualization/          # Reusable Plotly chart builders (Gantt, Pareto, Genome plots)
├── app/                        # Streamlit interactive dashboard pages & UI entry point (Phase 15)
├── models/                     # Serialized trained ML models & model metadata cards
├── experiments/                # Reproducible experiment runner scripts & scenario definitions
├── results/                    # Exported comparison tables, experiment logs, and report figures
├── docs/                       # Phase-by-phase architecture, schema, and research documentation
├── tests/                      # Pytest unit & integration tests mirroring src/
└── README.md                   # Project overview, roadmap, status, and quick navigation
```

---

## 2. Folder-by-Folder Responsibilities

| Folder | Purpose & Contents | Why Kept Separate |
|---|---|---|
| **`config/`** | Declarative YAML/JSON files specifying initial factory parameters (`M01`–`M04`, `P01`–`P06`, `PRD01`–`PRD05`), GA/NSGA-II settings, and random seeds. | Changing factory costs or experiment seeds requires editing config, not touching Python logic. |
| **`data/raw/`** | Untouched raw inputs (e.g., manually authored initial CSVs before validation). | Preserves original inputs for auditability (**Principle 5: Data Provenance**). |
| **`data/generated/`** | Output of `dataset_generator/` (synthetic orders, historical observations, disruption scenarios). | Clearly marks data as synthetically generated (**Principle 12**). |
| **`data/processed/`** | Cleaned tables and the SQLite `.db` repository file created after validation passes. | Guarantees downstream modules only consume validated data. |
| **`data/benchmarks/`** | External literature FJSP benchmark instances (if tested in later evaluation). | Strictly separates standard literature benchmarks from custom synthetic datasets (**Principle 12**). |
| **`data/schemas/`** | Formal schema specifications (column types, constraints, unit rules). | Centralizes validation rules instead of scattering checks across scripts. |
| **`dataset_generator/`** | Scripts for generating synthetic orders, routings, and simulated observations (Phase 4). | Keeps synthetic data creation cleanly decoupled from the main scheduling/ML runtime (`src/`). |
| **`src/data/`** | Modules 1–3: Data Ingestion, Data Validation & Processing, and SQLite Repository access layer. | Isolates file I/O and SQL queries from algorithmic code. |
| **`src/genome/`** | Module 4: Builds and queries the `NetworkX` Manufacturing Genome graph. | Keeps graph structure and traversal helpers reusable by Scheduling, Impact Analysis, and UI. |
| **`src/prediction/`** | Module 5: Leak-free feature builder, ML model training, evaluation, and inference wrappers. | Separates predictive modeling from deterministic scheduling rules. |
| **`src/scheduling/`** | Modules 6 & 12: Baseline scheduling heuristics and the **independent Schedule Validator**. | Allows validating any schedule regardless of which solver produced it (**Principle 4**). |
| **`src/optimization/`** | Module 7: Custom GA and `pymoo` NSGA-II schedule optimizers. | Isolates evolutionary search logic and chromosome representations. |
| **`src/simulation/`** | Modules 8 & 9: Factory execution simulator and Disruption Engine. | Ensures simulation time-stepping and event injection stay independent of rescheduling policies. |
| **`src/rescheduling/`** | Modules 10 & 11: Graph-guided Impact Analysis, Selective Rescheduling (with Scope Expansion), and Full Rescheduling baseline. | Houses the core research contribution cleanly for controlled comparison. |
| **`src/evaluation/`** | Module 13: KPI computation, schedule stability metrics, and experiment aggregation. | Ensures every algorithm is scored by the exact same metric definitions. |
| **`src/visualization/`** | Module 14: `Plotly` figure generators (Gantt charts, Pareto fronts, graph visuals). | Allows generating plots both in Jupyter/reports and inside the Streamlit app. |
| **`app/`** | Module 15: `Streamlit` UI layout, controls, and explainability views. | Keeps UI code thin—no optimization or constraint logic inside dashboard scripts (**Principle 2**). |
| **`models/`** | Saved ML model binaries (`.joblib`/`.pkl`) and evaluation metadata JSONs. | Allows reproducible inference without retraining on every dashboard launch. |
| **`experiments/`** | Experiment configurations and batch scripts comparing GA, NSGA-II, Selective Repair, and Full Rescheduling. | Organizes repeatable research trials (**Principle 6: Experiment Versioning**). |
| **`results/`** | Generated CSV/JSON benchmark outputs and exported charts. | Preserves experimental evidence separately from source code. |
| **`docs/`** | All Phase 1–15 project, architecture, schema, and research documents (`01_*.md`–`13_*.md`, etc.). | Maintains living technical documentation for project reviews and viva. |
| **`tests/`** | `pytest` unit and integration tests covering validation, graph construction, constraints, and simulation. | Catches regressions early as new phases are added. |
