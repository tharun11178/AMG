"""Standardized DisruptionEvent model & validation compatible with machine_events schema."""

from dataclasses import asdict, dataclass, field
import math
from typing import Any, Dict, Optional, Set

from src.disruptions.disruption_config import (
    DEFERRED_EVENT_TYPES,
    SUPPORTED_EVENT_TYPES,
    SUPPORTED_SEVERITIES,
)

ALL_KNOWN_EVENT_TYPES: Set[str] = set(SUPPORTED_EVENT_TYPES) | set(DEFERRED_EVENT_TYPES)


class InvalidDisruptionEventError(ValueError):
    """Raised when a disruption event has invalid timing, duration, type, or entity reference."""


@dataclass
class DisruptionEvent:
    """Standardized disruption event specification & runtime lifecycle record."""

    event_id: str
    scenario_id: str
    event_type: str
    event_start_time: float
    event_duration: float
    severity: str = "MEDIUM"
    machine_id: Optional[str] = None
    operation_id: Optional[str] = None
    recovery_time: Optional[float] = None
    event_status: str = "SCHEDULED"  # SCHEDULED -> ACTIVE -> RECOVERED (or DEFERRED_POLICY)
    description: str = ""
    generation_method: str = "manual"  # "manual" | "synthetic_random" | "dataset_loaded"
    random_seed: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.event_type = self.event_type.upper().strip()
        self.severity = self.severity.upper().strip()
        if not self.event_id:
            raise InvalidDisruptionEventError("event_id cannot be empty.")
        if self.event_type not in ALL_KNOWN_EVENT_TYPES:
            raise InvalidDisruptionEventError(
                f"Unsupported event_type {self.event_type!r}; known types: {sorted(ALL_KNOWN_EVENT_TYPES)}."
            )
        if self.severity not in SUPPORTED_SEVERITIES:
            raise InvalidDisruptionEventError(
                f"Invalid severity {self.severity!r}; expected one of {SUPPORTED_SEVERITIES}."
            )
        if math.isnan(self.event_start_time) or math.isinf(self.event_start_time) or self.event_start_time < 0.0:
            raise InvalidDisruptionEventError(
                f"event_start_time must be finite and >= 0, got {self.event_start_time!r}."
            )
        if math.isnan(self.event_duration) or math.isinf(self.event_duration) or self.event_duration <= 0.0:
            raise InvalidDisruptionEventError(
                f"event_duration must be finite and > 0, got {self.event_duration!r}."
            )

        if self.event_type in ("MACHINE_BREAKDOWN", "MACHINE_DOWNTIME", "MAINTENANCE") and not self.machine_id:
            raise InvalidDisruptionEventError(
                f"{self.event_type} requires a valid machine_id."
            )
        if self.event_type == "PROCESSING_DELAY" and not self.operation_id:
            raise InvalidDisruptionEventError("PROCESSING_DELAY requires a target operation_id.")

        if self.recovery_time is None:
            self.recovery_time = round(float(self.event_start_time) + float(self.event_duration), 4)
        elif self.recovery_time < self.event_start_time:
            raise InvalidDisruptionEventError("recovery_time cannot precede event_start_time.")

    def validate_references(
        self,
        valid_machines: Set[str],
        valid_operations: Set[str],
    ) -> None:
        """Verify event references exist in the target factory dataset."""
        if self.machine_id is not None and self.machine_id not in valid_machines:
            raise InvalidDisruptionEventError(
                f"Event {self.event_id} references nonexistent machine {self.machine_id!r}."
            )
        if self.operation_id is not None and self.operation_id not in valid_operations:
            raise InvalidDisruptionEventError(
                f"Event {self.event_id} references nonexistent operation {self.operation_id!r}."
            )

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["metadata"] = str(self.metadata) if self.metadata else ""
        return payload

    def to_machine_events_schema_dict(self) -> Optional[Dict[str, Any]]:
        """Map compatible machine events to Phase 3 machine_events_schema.json format."""
        schema_type_map = {
            "MACHINE_BREAKDOWN": "BREAKDOWN",
            "MACHINE_DOWNTIME": "BREAKDOWN",
            "MAINTENANCE": "MAINTENANCE",
            "MATERIAL_SHORTAGE": "MATERIAL_DELAY",
            "TOOL_FAILURE": "TOOL_FAILURE",
        }
        mapped = schema_type_map.get(self.event_type)
        if mapped is None:
            return None
        return {
            "event_id": self.event_id,
            "machine_id": self.machine_id,
            "event_type": mapped,
            "start_time": round(float(self.event_start_time), 4),
            "duration": round(float(self.event_duration), 4),
            "severity": self.severity,
            "description": self.description,
            "scenario_id": self.scenario_id,
        }
