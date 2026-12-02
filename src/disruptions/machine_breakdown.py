"""Machine breakdown handler helpers."""

from typing import Optional

from src.disruptions.disruption_event import DisruptionEvent


def create_machine_breakdown_event(
    event_id: str,
    scenario_id: str,
    machine_id: str,
    start_time: float,
    duration: float,
    severity: str = "HIGH",
    description: Optional[str] = None,
    generation_method: str = "manual",
    random_seed: Optional[int] = None,
) -> DisruptionEvent:
    """Create a validated MACHINE_BREAKDOWN disruption event."""
    return DisruptionEvent(
        event_id=event_id,
        scenario_id=scenario_id,
        machine_id=machine_id,
        event_type="MACHINE_BREAKDOWN",
        event_start_time=float(start_time),
        event_duration=float(duration),
        severity=severity,
        description=description or f"Simulated unexpected breakdown on {machine_id} at t={start_time} min.",
        generation_method=generation_method,
        random_seed=random_seed,
    )
