"""Processing-time delay handler helpers."""

from typing import Optional

from src.disruptions.disruption_event import DisruptionEvent


def create_processing_delay_event(
    event_id: str,
    scenario_id: str,
    operation_id: str,
    start_time: float,
    delay_duration: float,
    machine_id: Optional[str] = None,
    severity: str = "MEDIUM",
    description: Optional[str] = None,
    generation_method: str = "manual",
    random_seed: Optional[int] = None,
) -> DisruptionEvent:
    """Create a validated PROCESSING_DELAY event extending an operation's execution time."""
    return DisruptionEvent(
        event_id=event_id,
        scenario_id=scenario_id,
        machine_id=machine_id,
        operation_id=operation_id,
        event_type="PROCESSING_DELAY",
        event_start_time=float(start_time),
        event_duration=float(delay_duration),
        severity=severity,
        description=description or f"Simulated processing slowdown (+{delay_duration} min) on {operation_id}.",
        generation_method=generation_method,
        random_seed=random_seed,
        metadata={"delay_minutes": float(delay_duration)},
    )
