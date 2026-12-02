"""Pydantic v2 domain event models for AMG-DM in-process EventBus coordination."""

from datetime import datetime, timezone
from typing import Any, Dict, Tuple
import uuid

from pydantic import BaseModel, Field, field_validator

SUPPORTED_EVENT_TYPES: Tuple[str, ...] = (
    "DATASET_VALIDATED",
    "GRAPH_CREATED",
    "PREDICTION_COMPLETED",
    "SCHEDULE_GENERATED",
    "OPTIMIZATION_COMPLETED",
    "SIMULATION_STARTED",
    "SIMULATION_COMPLETED",
    "MACHINE_FAILURE_DETECTED",
    "DISRUPTION_DETECTED",
    "IMPACT_ANALYSIS_COMPLETED",
    "RESCHEDULING_COMPLETED",
    "SCHEDULE_VALIDATED",
    "EXPERIMENT_ANALYZED",
    "REPORT_EXPORTED",
)


class CommunicationEvent(BaseModel):
    """Standard internal domain event carrying traceable provenance and payload."""

    event_id: str = Field(default_factory=lambda: f"EVT-{uuid.uuid4().hex[:12].upper()}")
    event_type: str = Field(..., min_length=1)
    source_module: str = Field(..., min_length=1)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    scenario_id: str = "SC001"
    payload: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    sequence_number: int = 0

    @field_validator("event_type")
    @classmethod
    def _validate_event_type(cls, value: str) -> str:
        norm = value.strip().upper()
        if norm not in SUPPORTED_EVENT_TYPES:
            raise ValueError(f"Unsupported event_type {value!r}; expected one of {SUPPORTED_EVENT_TYPES}.")
        return norm
