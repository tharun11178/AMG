# Communication Event Catalog

All events adhere to `CommunicationEvent` (`event_id`, `sequence_number`, `event_type`, `source_module`, `timestamp`, `scenario_id`, `payload`, `metadata`) dispatched deterministically in FIFO order via `EventBus`.

| Event Type | Primary Source Module | Workflow Trigger & Payload Summary |
|---|---|---|
| `DATASET_VALIDATED` | `data_validation` | Phase 5 validation passed (`dataset_version`, `post_cleaning` error counts) |
| `GRAPH_CREATED` | `manufacturing_genome` | Phase 6 Knowledge Graph built & verified (`nodes=60`, `edges`) |
| `PREDICTION_COMPLETED` | `ml_prediction` | ML processing time/cost/energy matrix computed (`pair_count`, `source`) |
| `SCHEDULE_GENERATED` | `scheduling` | Baseline schedule generated (`schedule_id`, `algorithm`, `makespan`, `fallback_used`) |
| `OPTIMIZATION_COMPLETED` | `genetic_algorithm` / `nsga2_optimization` | GA or NSGA-II run completed (`algorithm`, `makespan` / front summary) |
| `SIMULATION_STARTED` | `factory_simulation` | Dynamic simulation episode initiated |
| `MACHINE_FAILURE_DETECTED` | `disruption_detection` | Breakdown trigger detected on machine (`event_id`, `machine_id`, `recovery_time`) |
| `DISRUPTION_DETECTED` | `disruption_detection` | General disruption recorded (breakdown, downtime, PM, or delay) |
| `IMPACT_ANALYSIS_COMPLETED` | `impact_analysis` | Genome traversal finished (`directly_affected_ops`, `precedence_dependent_ops`) |
| `RESCHEDULING_COMPLETED` | `intelligent_rescheduling` | Selective vs Full comparison complete (`comparison_summary`) |
| `SCHEDULE_VALIDATED` | `schedule_validation` | Independent feasibility verification finished (`is_feasible`) |
| `SIMULATION_COMPLETED` | `factory_simulation` | Simulation/recovery workflow completed |
| `EXPERIMENT_ANALYZED` | `experiment_analysis` | Cross-phase hypothesis analysis evaluated |
| `REPORT_EXPORTED` | `reporting` | Report artifact generated |
