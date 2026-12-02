# Phase 13 — Disruption Generation Strategy

Implemented in [disruption_generator.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/disruptions/disruption_generator.py).

## 1. Mode A: Manual Event Configuration (`build_manual_disruptions`)
Accepts explicit dictionaries specifying `event_type`, target `machine_id` or `operation_id`, `start_time`, `duration`, `severity`, and optional descriptions. Every manual event validates references against factory tables and sorts chronologically by `(event_start_time, event_id)`.

## 2. Mode B: Reproducible Synthetic Random Generation (`generate_random_disruptions`)
Generates configurable synthetic disruptions tagged explicitly with `generation_method = "synthetic_random"` and `random_seed`:
- **Configurable parameters:** `num_disruptions`, `event_types`, `candidate_machines`, `candidate_operations`, `start_time_range` (default `[30.0, 300.0]` min), `duration_range` (default `[20.0, 90.0]` min), `severity_weights` (default `LOW: 0.20, MEDIUM: 0.40, HIGH: 0.30, CRITICAL: 0.10`), and `random_seed`.
- For `PROCESSING_DELAY`, if planned operation windows are provided, trigger timestamps align inside active planned execution windows so synthetic delays impact real running operations cleanly.
- **Research Integrity Note:** These severity weights and uniform time/duration bounds are explicitly synthetic experimental assumptions—not empirical factory failure probabilities.
