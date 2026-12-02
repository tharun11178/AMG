"""Disruption lifecycle detector and direct vs indirect impact classifier."""

from typing import Any, Dict, List, Set

from src.disruptions.disruption_event import DisruptionEvent


class DisruptionDetector:
    """Tracks disruption states (new/active/recovered) and classifies direct vs indirect propagation."""

    def __init__(self, events: List[DisruptionEvent]) -> None:
        self.events_by_id: Dict[str, DisruptionEvent] = {e.event_id: e for e in events}
        self.detected_new_ids: List[str] = []
        self.active_ids: Set[str] = set()
        self.recovered_ids: Set[str] = set()
        self.directly_affected_ops: Dict[str, List[str]] = {}  # op_id -> list of disruption event_ids
        self.direct_mechanisms: Dict[str, str] = {}  # op_id -> direct cause label
        self.delayed_work_ops: Set[str] = set()

    def register_event_detected(self, event_id: str) -> None:
        if event_id not in self.detected_new_ids:
            self.detected_new_ids.append(event_id)
        self.active_ids.add(event_id)
        if event_id in self.events_by_id:
            self.events_by_id[event_id].event_status = "ACTIVE"

    def register_event_recovered(self, event_id: str, recovery_time: float) -> None:
        self.active_ids.discard(event_id)
        self.recovered_ids.add(event_id)
        if event_id in self.events_by_id:
            ev = self.events_by_id[event_id]
            ev.event_status = "RECOVERED"
            ev.recovery_time = round(float(recovery_time), 4)

    def mark_directly_affected(self, operation_id: str, event_id: str, mechanism: str) -> None:
        bucket = self.directly_affected_ops.setdefault(operation_id, [])
        if event_id not in bucket:
            bucket.append(event_id)
        if operation_id not in self.direct_mechanisms:
            self.direct_mechanisms[operation_id] = mechanism

    def mark_processing_delay(self, operation_id: str, event_id: str) -> None:
        self.delayed_work_ops.add(operation_id)
        self.mark_directly_affected(operation_id, event_id, "PROCESSING_TIME_DELAY")

    def snapshot(self) -> Dict[str, Any]:
        return {
            "total_events": len(self.events_by_id),
            "detected_events": list(self.detected_new_ids),
            "active_events": sorted(self.active_ids),
            "recovered_events": sorted(self.recovered_ids),
            "directly_affected_operations": sorted(self.directly_affected_ops.keys()),
        }
