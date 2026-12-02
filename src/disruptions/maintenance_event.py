"""Maintenance event handler helpers."""

from typing import Optional

from src.disruptions.disruption_event import DisruptionEvent


def create_maintenance_event(
    event_id: str,
    scenario_id: str,
    machine_id: str,
    start_time: float,
    duration: float,
    maintenance_type: str = "UNPLANNED_PM",
    severity: str = "LOW",
    description: Optional[str] = None,
    generation_method: str = "manual",
    random_seed: Optional[int] = None,
) -> DisruptionEvent:
    """Create a validated MAINTENANCE unavailability event."""
    return DisruptionEvent(
        event_id=event_id,
        scenario_id=scenario_id,
        machine_id=machine_id,
        event_type="MAINTENANCE",
        event_start_time=float(start_time),
        event_duration=float(duration),
        severity=severity,
        description=description or f"Simulated {maintenance_type} maintenance on {machine_id}.",
        generation_method=generation_method,
        random_seed=random_seed,
        metadata={"maintenance_type": maintenance_type, "maintenance_status": "SCHEDULED"},
    )
