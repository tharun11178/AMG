"""Structured simulation event logger."""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class SimulationLogEntry:
    """Single structured simulation log record."""

    timestamp: float
    event_type: str
    simulation_id: str
    machine_id: Optional[str]
    operation_id: Optional[str]
    order_id: Optional[str]
    description: str
    state_changes: str


class SimulationLogger:
    """Collects concise, machine-readable simulation lifecycle log entries."""

    def __init__(self, simulation_id: str) -> None:
        self.simulation_id = simulation_id
        self.entries: List[SimulationLogEntry] = []

    def log(
        self,
        timestamp: float,
        event_type: str,
        description: str,
        state_changes: str,
        machine_id: Optional[str] = None,
        operation_id: Optional[str] = None,
        order_id: Optional[str] = None,
    ) -> None:
        self.entries.append(
            SimulationLogEntry(
                timestamp=round(float(timestamp), 4),
                event_type=event_type,
                simulation_id=self.simulation_id,
                machine_id=machine_id,
                operation_id=operation_id,
                order_id=order_id,
                description=description,
                state_changes=state_changes,
            )
        )

    def to_dicts(self) -> List[Dict[str, Any]]:
        return [asdict(entry) for entry in self.entries]
