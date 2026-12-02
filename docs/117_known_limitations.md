# 117 — Known Technical & Research Limitations

1. **Synthetic Benchmark Scale (`V1`)**:
   - The validated factory comprises `4` machines (`M01`–`M04`), `5` orders (`O001`–`O005`), `25` operations, and `150` ML observations. Results demonstrate proof-of-concept feasibility rather than validated real-world industrial throughput.
2. **Quality Classifier Unavailability on V1**:
   - Extreme label imbalance (`6` positive defect observations out of `150` rows) resulted in `0.0` test precision/recall at threshold `0.5`. Phase 10 and Phase 15 intentionally block unreliable quality predictions rather than fabricating outputs.
3. **Order Tardiness Saturation on V1**:
   - Baseline and recovered schedules mostly finish inside generous V1 due dates (`0.0 min` tardiness across GA, NSGA-II, and Phase 14 recovered schedules), limiting tardiness separation under current order SLAs.
4. **Bottleneck Cascade Density (`M01`)**:
   - Because `M01` executes `44%` of baseline V1 operations (`11/25`), mid-shift disruptions on `M01` inherently trigger controlled expansion across multiple queued routes, narrowing the raw changed-operation difference between selective and full repair.
5. **Stationary Linear ML Duration Model**:
   - `UnifiedDurationEstimator` predicts deterministic point durations from Phase 10 linear regression (`R² = 0.935`) without stochastic cutting-time variance or dynamic tool wear updates inside Phase 14 optimization loops.
6. **Dashboard Technology Constraint on Windows Python 3.14**:
   - Because `streamlit`, `plotly`, and `scikit-learn` were absent and compiled `.pyd` binaries inside `pandas` fail Windows Application Control in this environment, the dashboard runs cleanly via pure-Python `FastAPI + Uvicorn + SVG + ReportLab`.
