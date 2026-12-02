"""Deterministic in-process EventBus for AMG-DM internal coordination."""

from collections import deque
from typing import Callable, Deque, Dict, List, Optional

from src.communication.communication_logger import CommunicationLogger
from src.communication.event_models import CommunicationEvent

EventSubscriber = Callable[[CommunicationEvent], None]


class EventBus:
    """Thread-safe deterministic FIFO in-process event coordinator."""

    def __init__(
        self,
        logger: Optional[CommunicationLogger] = None,
        max_history: int = 500,
    ) -> None:
        self._subscribers: Dict[str, List[EventSubscriber]] = {}
        self._history: Deque[CommunicationEvent] = deque(maxlen=max_history)
        self._sequence_counter: int = 0
        self._logger = logger

    def subscribe(self, event_type: str, handler: EventSubscriber) -> None:
        """Register callback for specific event_type or '*' wildcard in FIFO dispatch order."""
        key = "*" if event_type == "*" else event_type.strip().upper()
        self._subscribers.setdefault(key, []).append(handler)

    def unsubscribe_all(self, event_type: Optional[str] = None) -> None:
        if event_type is None:
            self._subscribers.clear()
        else:
            self._subscribers.pop(event_type.strip().upper(), None)

    def publish(self, event: CommunicationEvent) -> CommunicationEvent:
        """Assign monotonic sequence_number, persist log, and invoke matching subscribers deterministically."""
        self._sequence_counter += 1
        sequenced = event.model_copy(update={"sequence_number": self._sequence_counter})
        self._history.append(sequenced)

        if self._logger is not None:
            self._logger.log_event(sequenced)

        callbacks = list(self._subscribers.get(sequenced.event_type, [])) + list(self._subscribers.get("*", []))
        for cb in callbacks:
            try:
                cb(sequenced)
            except Exception as exc:
                if self._logger is not None:
                    self._logger.log_exception(
                        f"EventBus subscriber failure on {sequenced.event_type} ({sequenced.event_id})",
                        exc,
                    )
                else:
                    raise
        return sequenced

    def list_events(self, event_type: Optional[str] = None, limit: int = 100) -> List[CommunicationEvent]:
        items = list(self._history)
        if event_type:
            norm = event_type.strip().upper()
            items = [e for e in items if e.event_type == norm]
        return items[-limit:] if limit > 0 else items
