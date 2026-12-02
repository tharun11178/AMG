"""Manufacturing order progress tracking (PENDING -> RELEASED -> IN_PROGRESS -> COMPLETED)."""

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional


@dataclass
class OrderState:
    """Tracks release, operation completion progress, and completion time for an order."""

    order_id: str
    release_time: float
    due_time: float
    total_operations: int
    completed_operations: int = 0
    remaining_operations: int = 0
    order_completion_time: Optional[float] = None
    order_status: str = "PENDING"

    def __post_init__(self) -> None:
        self.remaining_operations = self.total_operations - self.completed_operations

    def release(self) -> None:
        if self.order_status == "PENDING":
            self.order_status = "RELEASED"

    def mark_in_progress(self) -> None:
        if self.order_status in ("PENDING", "RELEASED"):
            self.order_status = "IN_PROGRESS"

    def record_operation_completed(self, completion_time: float) -> bool:
        """Increment completion count; return True when the final operation finishes."""
        self.completed_operations += 1
        self.remaining_operations = max(0, self.total_operations - self.completed_operations)
        if self.completed_operations >= self.total_operations:
            self.order_completion_time = completion_time
            self.order_status = "COMPLETED"
            return True
        if self.order_status == "RELEASED":
            self.order_status = "IN_PROGRESS"
        return False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
