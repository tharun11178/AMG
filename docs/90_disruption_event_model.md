# Phase 13 — Standardized Disruption Event Data Model

Implemented in [disruption_event.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/disruptions/disruption_event.py). Every event stores:

| Field | Type / Valid Values | Meaning |
| :--- | :--- | :--- |
| `event_id` | `str` (`E001`...) | Unique identifier |
| `scenario_id` | `str` (`SC001`...) | Scenario scope |
| `event_type` | `MACHINE_BREAKDOWN`, `MACHINE_DOWNTIME`, `MAINTENANCE`, `PROCESSING_DELAY` (plus deferred `MATERIAL_SHORTAGE`, `TOOL_FAILURE`) | Disruption category |
| `event_start_time` | `float >= 0.0` (minutes) | Scheduled failure/outage/delay timestamp |
| `event_duration` | `float > 0.0` (minutes) | Unavailability outage length or added processing delay |
| `recovery_time` | `float` (minutes) | Computed or deferred machine recovery completion time |
| `severity` | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` | Impact tier |
| `machine_id` | `Optional[str]` | Required for machine outages; optional for non-machine events |
| `operation_id` | `Optional[str]` | Required for `PROCESSING_DELAY` |
| `event_status` | `SCHEDULED -> ACTIVE -> RECOVERED` | Lifecycle tracking updated by `DisruptionDetector` |
| `generation_method` | `manual` / `synthetic_random` | Explicitly distinguishes hand-configured vs synthetic events |
| `random_seed` | `Optional[int]` | Seed recorded for synthetic generation reproducibility |

`to_machine_events_schema_dict()` maps compatible machine events directly to Phase 3's `machine_events_schema.json`. Invalid references (`validate_references()`), negative timestamps, or non-positive durations raise `InvalidDisruptionEventError`.
