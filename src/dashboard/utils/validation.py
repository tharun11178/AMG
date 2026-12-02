"""Strict user-input validation helpers for ML prediction and disruption/rescheduling runs."""

from typing import Any, Dict, List, Set, Tuple


def validate_ml_input_payload(form: Dict[str, Any]) -> Tuple[bool, List[str], Dict[str, Any]]:
    """Validate manual ML operation input values strictly within physically valid bounds."""
    errors: List[str] = []
    cleaned: Dict[str, Any] = {}

    int_bounds = {
        "quantity": (1, 10000),
        "operation_complexity": (1, 10),
        "batch_size": (1, 10000),
        "machine_age": (0, 60),
        "product_complexity": (1, 10),
        "capability_level": (1, 5),
    }
    float_bounds = {
        "setup_time": (0.0, 240.0),
        "machine_speed_factor": (0.2, 5.0),
        "machine_hourly_cost": (10.0, 100000.0),
        "machine_power_kw": (0.5, 500.0),
        "machine_workload": (0.0, 1.0),
        "machine_reliability": (0.01, 1.0),
        "machine_availability": (0.01, 1.0),
        "product_weight_kg": (0.01, 10000.0),
        "material_hardness": (1.0, 1000.0),
        "material_density": (0.1, 30.0),
        "tool_condition": (0.01, 1.0),
        "tool_remaining_life": (0.0, 10000.0),
        "compatibility_score": (0.01, 1.0),
    }
    str_fields = ("process_id", "process_category", "machine_type", "material_type", "shift")

    for k, (lo, hi) in int_bounds.items():
        try:
            v = int(float(form.get(k, "")))
            if v < lo or v > hi:
                errors.append(f"{k} must be between {lo} and {hi} (got {v}).")
            else:
                cleaned[k] = v
        except (TypeError, ValueError):
            errors.append(f"{k} must be a valid integer.")

    for k, (lo, hi) in float_bounds.items():
        try:
            v = float(form.get(k, ""))
            if v < lo or v > hi:
                errors.append(f"{k} must be between {lo} and {hi} (got {v}).")
            else:
                cleaned[k] = v
        except (TypeError, ValueError):
            errors.append(f"{k} must be a valid number.")

    for k in str_fields:
        v = str(form.get(k, "")).strip()
        if not v:
            errors.append(f"{k} cannot be empty.")
        else:
            cleaned[k] = v

    return len(errors) == 0, errors, cleaned


def validate_disruption_form(
    event_type: str,
    machine_id: str,
    operation_id: str,
    start_time: float,
    duration: float,
    severity: str,
    policy: str,
    seed: int,
    valid_machines: Set[str],
    valid_operations: Set[str],
) -> Tuple[bool, List[str]]:
    """Reject invalid disruption event combinations prior to invoking Phase 13/14 engines."""
    errors: List[str] = []
    if event_type not in ("MACHINE_BREAKDOWN", "MACHINE_DOWNTIME", "MAINTENANCE", "PROCESSING_DELAY"):
        errors.append(f"Unsupported event_type: {event_type}")
    if event_type in ("MACHINE_BREAKDOWN", "MACHINE_DOWNTIME", "MAINTENANCE") and machine_id not in valid_machines:
        errors.append(f"Invalid machine_id {machine_id!r}.")
    if event_type == "PROCESSING_DELAY" and operation_id not in valid_operations:
        errors.append(f"Invalid operation_id {operation_id!r}.")
    if start_time < 0.0 or start_time > 2000.0:
        errors.append("start_time must be in [0.0, 2000.0] minutes.")
    if duration <= 0.0 or duration > 600.0:
        errors.append("duration must be in (0.0, 600.0] minutes.")
    if severity not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
        errors.append(f"Invalid severity: {severity}")
    if policy not in ("PREEMPTIVE_RESUME", "NON_PREEMPTIVE", "RESTART"):
        errors.append(f"Invalid interruption_policy: {policy}")
    if seed < 0 or seed > 999999:
        errors.append("random_seed must be between 0 and 999999.")
    return len(errors) == 0, errors
