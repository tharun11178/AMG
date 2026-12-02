# AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing

> **Project Status:** **All 15 Phases Completed & Integrated**  
> **Central Research Question:** *"Can a graph-guided selective rescheduling framework improve manufacturing recovery after disruptions while reducing unnecessary schedule changes compared with traditional full rescheduling approaches?"*  
> **Empirical Verdict (V1 Benchmark):** **Partially Supported** (`100%` feasibility parity, `53.8%` fewer machine reassignments, higher mean schedule stability `0.41` vs `0.39`, and `1.16x` mean speedup over 8 controlled scenarios + 10 seeded trials).

---

## 1. Project Overview & Main Features
**AMG-DM** is a modular Python manufacturing intelligence and decision-support framework for a **Flexible Job Shop Scheduling Problem (FJSP)** factory. It models operations, precedence chains, machine capabilities, tooling, materials, orders, and historical execution telemetry as a **Manufacturing Genome Knowledge Graph**, coupling ML duration/cost/energy prediction with single- and multi-objective scheduling, disruption simulation, and **Graph-Guided Selective Schedule Repair**.

Key features across the finished application (`src/dashboard/`):
- **Factory Overview (`/`)**: Machine capacities (`M01`–`M04`), customer orders (`O001`–`O005`), 25 operations, Phase 5 data validation integrity, Phase 8 baseline simulation KPIs, and Phase 11 bottleneck utilization.
- **Manufacturing Genome Explorer (`/genome`)**: Interactive Phase 6 `NetworkX` subgraph explorer supporting node-type filtering (`Machine`, `Product`, `Order`, `Operation`, `Process`, `Material`, `Tool`), incoming/outgoing edge inspection, and order workflow routing slices.
- **ML Prediction Pipeline (`/ml`)**: Live validated inference for processing time (`min`), cost (`INR`), and energy (`kWh`) via Phase 10 selected Linear Regression artifacts without retraining, alongside transparent surfacing of Phase 10 quality-model unavailability (`no_reliable_model_selected` on V1).
- **Scheduling & GA Explorer (`/scheduling`)**: Interactive SVG Gantt explorer with machine/order/status filters across `FCFS`, `SPT`, `EDD`, `PRIORITY`, and Phase 11 `GA` (`406.63 min` Makespan).
- **NSGA-II Pareto Analysis (`/nsga2`)**: Four trade-off scatter plots (`Makespan vs Cost`, `Energy`, `Tardiness`, `Cost vs Energy`), solution selector across `14` rank-1 feasible Pareto schedules (`PF01`–`PF14`), and side-by-side comparison.
- **Disruption Simulator (`/disruptions`)**: Inspect stored Phase 13 scenarios (`EXP01`–`EXP06`) or configure validated breakdowns, downtime, maintenance, and processing delays under `PREEMPTIVE_RESUME`, `NON_PREEMPTIVE`, and `RESTART` policies.
- **Selective vs Full Rescheduling (`/rescheduling`)**: Compare stored (`RESCH01`–`RESCH08`) or live Full Rescheduling Baseline vs Graph-Guided Selective Schedule Repair with conflict-driven unfreeze logs and operation audits.
- **Multi-Layer Explainability (`/explainability`)**: ML normalized feature weights (with strict causation disclaimer), Genome compatibility factors, disruption cascade tracking, per-operation change/preservation explanations, and Pareto trade-offs.
- **Research Experiments & Hypothesis Evaluation (`/experiments`)**: Estimator-aligned cross-phase benchmarks (`FCFS` through `NSGA-II`, `Full` vs `Selective`) plus objective 6-criterion evaluation of the central hypothesis.
- **Report Generation (`/reports`)**: On-demand downloadable **CSV, Markdown, HTML, and ReportLab PDF** packs for all 7 research views.

---

## 2. System Architecture (Phases 1–15)
```text
Phase 1-3  Scope, Architecture & JSON Schemas           (data/schemas/, docs/01-19)
Phase 4-5  Synthetic Factory Generator & Cleaning        (src/data_generation/, src/data_validation/)
Phase 6    Manufacturing Genome Knowledge Graph (60 nodes)(src/manufacturing_genome/, NetworkX)
Phase 7-8  FJSP Baselines & Discrete-Event Simulator     (src/scheduling/, src/simulation/)
Phase 9-10 ML Training, Leakage Audit & Selection        (src/ml/, artifacts/ml_models/)
Phase 11   Single-Objective Genetic Algorithm            (src/optimization/genetic_algorithm/)
Phase 12   NSGA-II Multi-Objective Optimization          (src/optimization/nsga2/)
Phase 13   Disruption Detection & Event Simulation       (src/disruptions/)
Phase 14   Graph-Guided Selective Repair vs Full Repair  (src/rescheduling/)
Phase 15   Unified FastAPI Dashboard & PDF/CSV Reporting (src/dashboard/)
```

---

## 3. Technology Stack
- **Language**: Python `3.10+` (verified on Python `3.14.6`)
- **Web Dashboard & Server**: `FastAPI`, `Uvicorn`, `python-multipart`, pure-Python interactive SSR HTML5 + `<svg>` visualizations
- **Knowledge Graph**: `NetworkX` (`graph.json` — `60` nodes, typed directed relationships)
- **Reporting & Testing**: `ReportLab` (`PDF`), stdlib `csv`/`json`/`html`, `pytest`, `httpx`
- *(Note: On restricted Windows environments where compiled `.pyd` binaries inside `pandas` fail DLL policies, all modules execute purely using the verified dependencies listed in `requirements.txt`.)*

---

## 4. Dataset Description (`data/processed/v1/`)
Synthetic benchmark modeling a multi-product Flexible Job Shop (`V1`, validated with zero post-cleaning schema/FK errors):
- **Machines (`4`)**: `M01`–`M04` with distinct machine types, speed factors, hourly INR rates, and kW draw.
- **Products (`5`) & Materials (`5`) & Tools (`10`) & Processes (`6`)**.
- **Orders (`5`) & Operations (`25`)**: `O001`–`O005` (`4–6` sequential precedence operations per order) with `operation_machine_compatibility` mapping FJSP flexibility.
- **Observations (`150`)**: Split cleanly by scenario (`90` train / `30` val / `30` test) for Phase 9/10 ML pipelines.

---

## 5. Module Structure
```text
Amg demo/
├── artifacts/               # Genome graph, ML models, Phase 11/12/14 plots & Phase 15 exports
├── data/                    # Schemas, synthetic/cleaned CSVs, simulation, schedule & experiment CSVs
├── docs/                    # Full engineering documentation (01 through 118)
├── src/
│   ├── data_generation/
│   ├── data_validation/
│   ├── manufacturing_genome/
│   ├── scheduling/
│   ├── simulation/
│   ├── ml/
│   ├── optimization/
│   ├── disruptions/
│   ├── rescheduling/
│   ├── communication/       # Centralized Communication Layer (Router, Registry, EventBus, API)
│   └── dashboard/           # Phase 15 unified application (app.py, streamlit_ui.py, services/, pages/, components/, utils/)
├── tests/                   # Comprehensive unit, integration, route & export tests (Phases 4-15)
├── .env.example
└── requirements.txt
```

---

## 6. Installation & Execution
```bash
# 1. Install verified dependencies
pip install -r requirements.txt

# 2. (Optional) Configure host/port
cp .env.example .env

# 3. Launch on Streamlit / Streamlit Community Cloud:
streamlit run src/dashboard/app.py

# OR launch FastAPI + Communication HTTP API directly:
uvicorn src.dashboard.app:app --host 127.0.0.1 --port 8501
```
Open `http://127.0.0.1:8501/` in a browser.

---

## 7. Experiment Workflow & Key Empirical Findings
- **ML-Aligned Optimization (V1)**:
  - `FCFS` Makespan `484.88 min` -> `GA (Best S42)` `406.63 min` (`-16.14%`), `0.0 min` tardiness.
  - `NSGA-II`: `14` rank-1 Pareto schedules spanning `406.63 min / 6485.63 INR / 100.695 kWh` (`PF01`) to `462.75 min / 6385.70 INR / 98.575 kWh` (`PF14`).
- **Disruption Recovery (`RESCH01`–`RESCH08` + 10 Multi-Seed Trials)**:
  - No-Rescheduling mean makespan: `449.95 min`
  - Full Rescheduling mean makespan: `444.37 min` (`15.25` mean changed ops, `13` total machine reassignments, SSI `0.39`)
  - Graph-Guided Selective Rescheduling mean makespan: `444.69 min` (`14.75` mean changed ops, `6` total machine reassignments — **53.8% reduction**, SSI `0.41`, **`1.16x`** runtime speedup; wins makespan across all 6 seeds on rolling multi-breakdown `RESCH06`: `429.54–431.27` vs `439.70–447.24 min`).

---

## 8. Testing
Run the full multi-phase verification suite:
```bash
python -m pytest tests/dashboard tests/rescheduling tests/disruptions tests/optimization tests/ml tests/simulation tests/scheduling tests/manufacturing_genome tests/data_validation tests/data_generation -q
```
Verified result: **`89 passed` in `50.36s`** (`0` failures, `0` skipped).

---

## 9. Known Limitations
- Built and evaluated on a **synthetic V1 factory (`4` machines, `5` orders, `25` operations)** rather than live industrial telemetry; results demonstrate algorithmic methodology rather than physical plant deployment.
- **Quality risk classification** has no selected model on V1 due to extreme class imbalance (`6` defect observations out of `150` rows).
- **Order due-date slack** yields `0.0 min` tardiness across recovered V1 runs, emphasizing makespan, schedule stability, and machine reassignments as primary V1 discriminators.
- See [`docs/117_known_limitations.md`](docs/117_known_limitations.md) for the complete register.
#   A M G 
 
 #   A M G 
 
 