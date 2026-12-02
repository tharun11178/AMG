# 115 — System Testing & Verification Report (Phases 4–15)

## 1. Automated Pytest Suite Summary
Command executed:
```powershell
python -m pytest tests/dashboard tests/rescheduling tests/disruptions tests/optimization tests/ml tests/simulation tests/scheduling tests/manufacturing_genome tests/data_validation tests/data_generation -q
```
- **Total Tests Executed**: `89`
- **Passed**: `89` (`100%`)
- **Failed / Skipped**: `0` failed, `0` skipped
- **Execution Time**: `50.36s` (`Python 3.14.6`, `pytest 9.1.1`)

## 2. Phase 15 Dashboard Test Coverage (`tests/dashboard/`)
- `test_data_integration_and_path_traversal_guard`: Rejects out-of-root path probes (`UnsafePathError`), handles missing JSON/CSV directories cleanly without fabricating fallback values.
- `test_factory_genome_scheduling_and_nsga2_services`: Validates `4` machines, `5` orders, `25` operations, `60`-node Manufacturing Genome graph traversal, schedule filtering across `FCFS/SPT/EDD/PRIORITY/GA`, and `14` NSGA-II Pareto schedules.
- `test_ml_validation_prediction_and_honest_quality_status`: Verifies Phase 10 regression predictions, strict input range rejections, and honest `no_reliable_model_selected` quality classification surfacing.
- `test_live_disruption_rescheduling_and_hypothesis_evaluation`: Exercises invalid disruption rejection, live Phase 13 simulation, live Phase 14 Full vs Selective comparison (`100%` feasibility parity), and programmatic 6-criterion hypothesis evaluation.
- `test_all_dashboard_get_routes_and_filters`: Verifies HTTP `200` and zero Python tracebacks across all `11` GET endpoints (`/health`, `/`, `/genome`, `/ml`, `/scheduling`, `/nsga2`, `/disruptions`, `/rescheduling`, `/explainability`, `/experiments`, `/reports`).
- `test_ml_prediction_post_workflow_valid_and_invalid` & `test_disruption_and_rescheduling_post_workflows`: Verifies form POST workflows end-to-end.
- `test_report_exports_csv_md_html_and_pdf`: Validates CSV, Markdown, HTML, and `%PDF-1.4` ReportLab downloads across all `7` report packs plus `400` handling for invalid report IDs.

## 3. Live ASGI HTTP Probe Verification
Started live `uvicorn.Server` (`127.0.0.1:18501`) and probed all `11` routes plus `/reports/download?report=final_research_summary&fmt=pdf` over TCP (`httpx`), confirming HTTP `200` across all pages and valid `application/pdf` binary output (`4369` bytes).
