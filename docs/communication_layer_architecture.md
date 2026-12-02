# Communication Layer Architecture

## 1. What is a Communication Layer & Why Does AMG-DM Need It?
A **Communication Layer** is a centralized coordination middleware that manages requests, responses, contracts, events, error handling, and audit logging across functional modules. Before this extension, AMG-DM modules communicated through point-to-point Python imports with heterogeneous return shapes (tuples, dataclasses, raw dicts), lacking uniform validation, standardized error codes, fallback orchestration, and cross-module observability.

## 2. Layered System Diagram
```text
+-------------------------------------------------------------------+
|               Dashboard / User Interface (Phase 15)               |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|        FastAPI API Interface (/api/health, /api/modules,          |
|   /api/communication/request, /events, /logs, & HTML UI routes)   |
+-------------------------------------------------------------------+
                                  |
                                  v
+===================================================================+
|                      COMMUNICATION LAYER                          |
|  - ModuleServiceRegistry     - MessageRouter                      |
|  - ContractValidator (Pydantic + data/schemas/*.json)             |
|  - EventBus (In-Process FIFO) - ErrorHandler & Timeout Guard      |
|  - CommunicationLogger (Python logging + SQLite persistence)      |
+===================================================================+
                                  |
                                  v
+-------------------------------------------------------------------+
|  15 Functional Module Adapters (Phases 4-15, Unmodified Logic)    |
|  data_ingestion | data_validation | manufacturing_genome          |
|  ml_prediction  | scheduling      | genetic_algorithm             |
|  nsga2_optimization | factory_simulation | disruption_detection   |
|  impact_analysis | intelligent_rescheduling | schedule_validation |
|  experiment_analysis | reporting  | dashboard                     |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|    CSV Datasets, NetworkX graph.json, SQLite comm_logs, Artifacts |
+-------------------------------------------------------------------+
```

## 3. Architectural Distinctions & Student Design Answers
1. **Communication Layer vs Data Layer**: The **Data Layer** stores and reads CSVs, JSON schemas, SQLite rows, and `graph.json`. The **Communication Layer** governs *how modules invoke and notify each other* at runtime without directly reading one another's internal files.
2. **Communication Layer vs API Layer**: The **API Layer** (`src/communication/api.py`, FastAPI) handles external HTTP serialization and HTTP status codes (`200`, `404`, `422`, `503`, `504`). The **Communication Layer** is HTTP-agnostic and works cleanly in-process across Python workflows.
3. **How Modules Communicate**: Callers build a `CommunicationRequest` (`source_module`, `target_module`, `action`, `payload`) and send it via `CommunicationManager.send_request(...)`, receiving a uniform `CommunicationResponse` (`SUCCESS`, `FALLBACK`, `ERROR`, `UNAVAILABLE`, `VALIDATION_ERROR`, `TIMEOUT`).
4. **How Event-Driven Communication Works**: `EventBus` lets modules publish domain facts (e.g., `GRAPH_CREATED`, `MACHINE_FAILURE_DETECTED`) annotated with monotonic `sequence_number`s so subscribed listeners react without caller coupling.
5. **Why an In-Process EventBus?**: All AMG-DM engines run in one Python process. An in-process FIFO `EventBus` avoids distributed broker deployment overhead, preserves deterministic replay for academic experiments, and keeps debugging transparent.
6. **Why Pydantic?**: Pydantic enforces strict runtime schema parsing, strips empty strings, validates enums/event types, serializes timestamps cleanly to JSON, and integrates natively with FastAPI.
7. **Error Handling**: `MessageRouter` and `error_handler.py` catch unknown modules (`ERR_UNKNOWN_MODULE`), disabled modules (`ERR_MODULE_UNAVAILABLE`), unsupported actions (`ERR_ACTION_UNSUPPORTED`), contract failures (`ERR_CONTRACT_VIOLATION`), timeouts (`ERR_TIMEOUT`), and runtime exceptions (`ERR_INTERNAL_EXECUTION`) — logging every failure without silent swallowing.
8. **Modularity & Maintainability**: Existing Phase 4–14 engines remain untouched; adapters expose uniform actions and new modules can be swapped or mocked cleanly in tests.
9. **Current Limitations**: Synchronous single-node execution; SQLite logs use local file locking (unsuitable for high-concurrency distributed clusters); timeout cancellation uses worker threads rather than OS process killing for pure-CPU loops.
10. **When Would Kafka or RabbitMQ Become Necessary?**: Only when AMG-DM scales across physically distributed shop-floor PLCs, multiple worker hosts, asynchronous replayable event streaming at high throughput, or durable cross-process message queues across microservices.
