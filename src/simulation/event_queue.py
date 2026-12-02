"""Chronological min-heap event queue with deterministic tie-breaking."""

from dataclasses import dataclass, field
import heapq
from typing import Any, Dict, List, Optional

EVENT_ORDER_RELEASE = "ORDER_RELEASE"
EVENT_OPERATION_START = "OPERATION_START"
EVENT_OPERATION_COMPLETE = "OPERATION_COMPLETE"
EVENT_MACHINE_IDLE = "MACHINE_IDLE"
EVENT_ORDER_COMPLETE = "ORDER_COMPLETE"

# Deterministic priority at identical timestamps:
# releases -> op completions -> machine freed -> order completion -> new starts
EVENT_TYPE_PRIORITY: Dict[str, int] = {
    EVENT_ORDER_RELEASE: 1,
    EVENT_OPERATION_COMPLETE: 2,
    EVENT_MACHINE_IDLE: 3,
    EVENT_ORDER_COMPLETE: 4,
    EVENT_OPERATION_START: 5,
}


@dataclass(frozen=True)
class SimulationEvent:
    """Single timestamped discrete factory execution event."""

    event_id: str
    event_type: str
    simulation_time: float
    related_machine_id: Optional[str] = None
    related_operation_id: Optional[str] = None
    related_order_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class EventQueue:
    """Priority queue popping events strictly in (time, priority, insertion_seq) order."""

    def __init__(self) -> None:
        self._heap: List[tuple] = []
        self._seq: int = 0
        self._counter: int = 0

    def next_event_id(self) -> str:
        self._counter += 1
        return f"SIM-EVT-{self._counter:05d}"

    def push(self, event: SimulationEvent) -> None:
        if event.simulation_time < 0:
            raise ValueError(f"Event time cannot be negative: {event}")
        prio = EVENT_TYPE_PRIORITY.get(event.event_type, 99)
        self._seq += 1
        heapq.heappush(self._heap, (float(event.simulation_time), prio, self._seq, event))

    def pop(self) -> SimulationEvent:
        if not self._heap:
            raise IndexError("Cannot pop from an empty EventQueue.")
        _, _, _, event = heapq.heappop(self._heap)
        return event

    def peek_time(self) -> Optional[float]:
        return self._heap[0][0] if self._heap else None

    def is_empty(self) -> bool:
        return len(self._heap) == 0

    def __len__(self) -> int:
        return len(self._heap)

    def pending_events(self) -> List[SimulationEvent]:
        """Return a sorted snapshot of queued events without modifying the queue."""
        return [item[3] for item in sorted(self._heap, key=lambda x: (x[0], x[1], x[2]))]
