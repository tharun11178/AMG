"""Machine execution state tracking (IDLE / BUSY) and transition history."""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class MachineState:
    """Tracks live state, active operation, and accumulated busy/idle times for one machine."""

    machine_id: str
    current_status: str = "IDLE"
    current_operation_id: Optional[str] = None
    busy_start_time: Optional[float] = None
    busy_until: Optional[float] = None
    accumulated_busy_time: float = 0.0
    accumulated_idle_time: float = 0.0
    last_transition_time: float = 0.0
    history: List[Dict[str, Any]] = field(default_factory=list)

    def start_operation(self, operation_id: str, start_time: float, end_time: float) -> None:
        """Transition machine from IDLE to BUSY; forbids overlapping operations."""
        if self.current_status != "IDLE":
            raise RuntimeError(
                f"Machine {self.machine_id} cannot start {operation_id} while {self.current_status} (running {self.current_operation_id})."
            )
        if start_time > self.last_transition_time:
            self.accumulated_idle_time = round(
                self.accumulated_idle_time + (start_time - self.last_transition_time), 4
            )
        self.current_status = "BUSY"
        self.current_operation_id = operation_id
        self.busy_start_time = start_time
        self.busy_until = end_time
        self.last_transition_time = start_time
        self.history.append(
            {
                "machine_id": self.machine_id,
                "timestamp": start_time,
                "from_status": "IDLE",
                "to_status": "BUSY",
                "operation_id": operation_id,
            }
        )

    def complete_operation(self, operation_id: str, completion_time: float) -> None:
        """Accumulate busy time and return machine to IDLE when operation finishes."""
        if self.current_status != "BUSY" or self.current_operation_id != operation_id:
            raise RuntimeError(
                f"Machine {self.machine_id} cannot complete {operation_id}; current state={self.current_status}, active={self.current_operation_id}."
            )
        start_t = self.busy_start_time if self.busy_start_time is not None else completion_time
        duration = max(0.0, completion_time - float(start_t))
        self.accumulated_busy_time = round(self.accumulated_busy_time + duration, 4)
        self.current_status = "IDLE"
        self.current_operation_id = None
        self.busy_start_time = None
        self.busy_until = None
        self.last_transition_time = completion_time
        self.history.append(
            {
                "machine_id": self.machine_id,
                "timestamp": completion_time,
                "from_status": "BUSY",
                "to_status": "IDLE",
                "operation_id": operation_id,
            }
        )

    def finalize_at(self, horizon_end: float) -> None:
        """Account for trailing IDLE time up to simulation horizon_end."""
        if self.current_status == "IDLE" and horizon_end > self.last_transition_time:
            self.accumulated_idle_time = round(
                self.accumulated_idle_time + (horizon_end - self.last_transition_time), 4
            )
            self.last_transition_time = horizon_end

    def to_summary_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data.pop("history", None)
        return data
