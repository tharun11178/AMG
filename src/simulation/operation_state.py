"""Operation execution state tracking (PENDING, READY, RUNNING, COMPLETED, BLOCKED)."""

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional

VALID_OPERATION_STATUSES = {"PENDING", "READY", "RUNNING", "COMPLETED", "BLOCKED"}


@dataclass
class OperationState:
    """Tracks planned vs actual timing and lifecycle status for a single operation."""

    operation_id: str
    order_id: str
    assigned_machine_id: str
    planned_start_time: float
    planned_end_time: float
    actual_start_time: Optional[float] = None
    actual_end_time: Optional[float] = None
    processing_duration: float = 0.0
    ready_time: Optional[float] = None
    waiting_time: float = 0.0
    execution_status: str = "PENDING"

    def mark_ready(self, current_time: float) -> None:
        if self.execution_status in ("RUNNING", "COMPLETED"):
            return
        if self.ready_time is None:
            self.ready_time = current_time
        self.execution_status = "READY"

    def mark_blocked(self) -> None:
        if self.execution_status not in ("RUNNING", "COMPLETED"):
            self.execution_status = "BLOCKED"

    def start_execution(self, current_time: float) -> None:
        if self.execution_status not in ("READY", "BLOCKED", "PENDING"):
            raise RuntimeError(f"Operation {self.operation_id} cannot start from {self.execution_status}.")
        if self.ready_time is None:
            self.ready_time = current_time
        self.actual_start_time = current_time
        self.waiting_time = round(max(0.0, current_time - self.ready_time), 4)
        self.execution_status = "RUNNING"

    def complete_execution(self, current_time: float) -> None:
        if self.execution_status != "RUNNING":
            raise RuntimeError(f"Operation {self.operation_id} cannot complete from {self.execution_status}.")
        self.actual_end_time = current_time
        start_t = self.actual_start_time if self.actual_start_time is not None else current_time
        self.processing_duration = round(current_time - float(start_t), 4)
        self.execution_status = "COMPLETED"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
