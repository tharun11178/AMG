# Communication Layer HTTP & Python API Reference

## 1. FastAPI Endpoints (Mounted cleanly on main Dashboard Server `:8501`)
- **`GET /api/health`**: Reports Communication Layer readiness, count of registered modules (`15`), available modules, and loaded JSON schemas (`11`).
- **`GET /api/modules`**: Lists all `15` registered AMG-DM modules with responsibilities, phase tags, availability status, and supported actions.
- **`POST /api/communication/request`**: Accepts JSON `CommunicationRequest` payload, routes through `ContractValidator` + `MessageRouter`, logs into SQLite `request_logs`, and returns `CommunicationResponse` (`200`, `404`, `422`, `503`, `504`, `500`).
- **`GET /api/communication/events?event_type=...&limit=100`**: Returns sequenced domain events from in-process `EventBus`.
- **`GET /api/communication/logs?limit=100`**: Returns recent audited request exchanges and event logs.

## 2. Python Workflows (`CommunicationManager`)
- `run_workflow_dataset_to_genome(dataset_version="v1")`
- `run_workflow_ml_to_scheduling(algorithm="FCFS", scenario_id="SC001")` *(automatically invokes Phase 7 fallback estimator with `ResponseStatus.FALLBACK` if `ml_prediction` is unavailable)*
- `run_workflow_optimization(method="GA", population_size=12, generations=8, random_seed=42)`
- `run_workflow_disruption_to_rescheduling(specs=None, interruption_policy="PREEMPTIVE_RESUME", ...)`
- `dispatch_dashboard_request(target_module, action, payload)`
