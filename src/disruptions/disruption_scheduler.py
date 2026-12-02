"""Schedule loading bridge & extended discrete-event machine states/priority queue."""

import heapq
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.disruptions.disruption_config import DisruptionConfig
from src.disruptions.disruption_event import DisruptionEvent
from src.scheduling.schedule_builder import BuiltSchedule, ScheduledOperation
from src.scheduling.scheduling_config import SchedulingConfig
from src.scheduling.scheduling_engine import run_single_schedule
from src.simulation.event_queue import (
    EVENT_MACHINE_IDLE,
    EVENT_OPERATION_COMPLETE,
    EVENT_OPERATION_START,
    EVENT_ORDER_COMPLETE,
    EVENT_ORDER_RELEASE,
    SimulationEvent,
)
from src.simulation.machine_state import MachineState

# Extended disruption event queue constants
EVENT_MACHINE_BREAKDOWN = "MACHINE_BREAKDOWN"
EVENT_MACHINE_DOWNTIME_START = "MACHINE_DOWNTIME_START"
EVENT_MACHINE_DOWNTIME_END = "MACHINE_DOWNTIME_END"
EVENT_MAINTENANCE_START = "MAINTENANCE_START"
EVENT_MAINTENANCE_END = "MAINTENANCE_END"
EVENT_MACHINE_RECOVERY_START = "MACHINE_RECOVERY_START"
EVENT_MACHINE_RECOVERY_COMPLETE = "MACHINE_RECOVERY_COMPLETE"
EVENT_PROCESSING_DELAY = "PROCESSING_DELAY"

# Strict deterministic same-timestamp tie-breaking:
# 1. ORDER_RELEASE
# 2. OPERATION_COMPLETE (completed jobs finish cleanly at exact boundary)
# 3. Recovery/outage completions (machine recovers cleanly before new starts)
# 4. MACHINE_IDLE
# 5. ORDER_COMPLETE
# 6. Outage starts & delays (happen BEFORE simultaneous OPERATION_START)
# 7. MACHINE_RECOVERY_START
# 8. OPERATION_START
EXTENDED_EVENT_PRIORITY: Dict[str, int] = {
    EVENT_ORDER_RELEASE: 1,
    EVENT_OPERATION_COMPLETE: 2,
    EVENT_MACHINE_DOWNTIME_END: 3,
    EVENT_MAINTENANCE_END: 3,
    EVENT_MACHINE_RECOVERY_COMPLETE: 3,
    EVENT_MACHINE_IDLE: 4,
    EVENT_ORDER_COMPLETE: 5,
    EVENT_MACHINE_BREAKDOWN: 6,
    EVENT_MACHINE_DOWNTIME_START: 6,
    EVENT_MAINTENANCE_START: 6,
    EVENT_PROCESSING_DELAY: 6,
    EVENT_MACHINE_RECOVERY_START: 7,
    EVENT_OPERATION_START: 8,
}

VALID_MACHINE_TRANSITIONS: Dict[str, set] = {
    "IDLE": {"BUSY", "OFFLINE", "MAINTENANCE"},
    "BUSY": {"IDLE", "OFFLINE", "MAINTENANCE"},
    "OFFLINE": {"RECOVERING", "IDLE"},
    "MAINTENANCE": {"RECOVERING", "IDLE"},
    "RECOVERING": {"IDLE", "OFFLINE"},
}


class InvalidMachineTransitionError(RuntimeError):
    """Raised when a forbidden machine state transition is attempted."""


@dataclass
class DisruptableMachineState(MachineState):
    """Extends Phase 8 MachineState with OFFLINE, MAINTENANCE, & RECOVERING lifecycle tracking."""

    accumulated_downtime: float = 0.0
    accumulated_maintenance_time: float = 0.0
    accumulated_recovery_time: float = 0.0
    wasted_rework_time: float = 0.0
    active_disruption_id: Optional[str] = None
    preempted_operation_id: Optional[str] = None
    deferred_disruptions: List[DisruptionEvent] = field(default_factory=list)

    def _record_transition(
        self, timestamp: float, to_status: str, operation_id: Optional[str] = None, disruption_id: Optional[str] = None
    ) -> None:
        from_status = self.current_status
        allowed = VALID_MACHINE_TRANSITIONS.get(from_status, set())
        if to_status not in allowed:
            raise InvalidMachineTransitionError(
                f"Invalid state transition on {self.machine_id}: {from_status} -> {to_status}."
            )
        elapsed = max(0.0, timestamp - self.last_transition_time)
        if from_status == "IDLE":
            self.accumulated_idle_time = round(self.accumulated_idle_time + elapsed, 4)
        elif from_status == "BUSY":
            self.accumulated_busy_time = round(self.accumulated_busy_time + elapsed, 4)
        elif from_status == "OFFLINE":
            self.accumulated_downtime = round(self.accumulated_downtime + elapsed, 4)
        elif from_status == "MAINTENANCE":
            self.accumulated_maintenance_time = round(self.accumulated_maintenance_time + elapsed, 4)
        elif from_status == "RECOVERING":
            self.accumulated_recovery_time = round(self.accumulated_recovery_time + elapsed, 4)

        self.current_status = to_status
        self.last_transition_time = timestamp
        self.history.append(
            {
                "machine_id": self.machine_id,
                "timestamp": round(timestamp, 4),
                "from_status": from_status,
                "to_status": to_status,
                "operation_id": operation_id,
                "disruption_id": disruption_id,
            }
        )

    def start_operation(self, operation_id: str, start_time: float, end_time: float) -> None:
        if self.current_status != "IDLE":
            raise InvalidMachineTransitionError(
                f"Machine {self.machine_id} cannot start {operation_id} while {self.current_status}."
            )
        self._record_transition(start_time, "BUSY", operation_id=operation_id)
        self.current_operation_id = operation_id
        self.busy_start_time = start_time
        self.busy_until = end_time

    def complete_operation(self, operation_id: str, completion_time: float) -> None:
        if self.current_status != "BUSY" or self.current_operation_id != operation_id:
            raise InvalidMachineTransitionError(
                f"Machine {self.machine_id} cannot complete {operation_id} in status {self.current_status}."
            )
        self._record_transition(completion_time, "IDLE", operation_id=operation_id)
        self.current_operation_id = None
        self.busy_start_time = None
        self.busy_until = None

    def enter_outage(
        self,
        timestamp: float,
        target_status: str,
        disruption_id: str,
        count_preempted_work_as_rework: bool = False,
    ) -> Tuple[Optional[str], float]:
        """Transition IDLE or BUSY machine into OFFLINE or MAINTENANCE; returns (preempted_op_id, worked_time)."""
        preempted_op: Optional[str] = None
        worked = 0.0
        if self.current_status == "BUSY":
            preempted_op = self.current_operation_id
            start_t = self.busy_start_time if self.busy_start_time is not None else timestamp
            worked = round(max(0.0, timestamp - float(start_t)), 4)
            if count_preempted_work_as_rework:
                self.wasted_rework_time = round(self.wasted_rework_time + worked, 4)

        self._record_transition(timestamp, target_status, operation_id=preempted_op, disruption_id=disruption_id)
        self.active_disruption_id = disruption_id
        if preempted_op:
            self.preempted_operation_id = preempted_op
            self.current_operation_id = None
            self.busy_start_time = None
            self.busy_until = None
        return preempted_op, worked

    def start_recovery(self, timestamp: float, disruption_id: str) -> None:
        self._record_transition(timestamp, "RECOVERING", disruption_id=disruption_id)

    def complete_recovery(self, timestamp: float, disruption_id: str) -> Optional[str]:
        self._record_transition(timestamp, "IDLE", disruption_id=disruption_id)
        self.active_disruption_id = None
        resumed = self.preempted_operation_id
        self.preempted_operation_id = None
        return resumed


class DisruptionEventQueue:
    """Deterministic discrete-event heap honoring EXTENDED_EVENT_PRIORITY + cancellation."""

    def __init__(self) -> None:
        self._heap: List[tuple] = []
        self._seq: int = 0
        self._counter: int = 0
        self.cancelled_event_ids: set = set()

    def next_event_id(self) -> str:
        self._counter += 1
        return f"SIM-EVT-{self._counter:05d}"

    def push(self, event: SimulationEvent) -> None:
        if event.simulation_time < 0:
            raise ValueError(f"Event time cannot be negative: {event}")
        prio = EXTENDED_EVENT_PRIORITY.get(event.event_type, 99)
        self._seq += 1
        heapq.heappush(self._heap, (float(event.simulation_time), prio, self._seq, event))

    def cancel(self, event_id: str) -> None:
        self.cancelled_event_ids.add(event_id)

    def pop(self) -> SimulationEvent:
        while self._heap:
            _, _, _, event = heapq.heappop(self._heap)
            if event.event_id not in self.cancelled_event_ids:
                return event
        raise IndexError("Cannot pop from empty DisruptionEventQueue.")

    def is_empty(self) -> bool:
        while self._heap and self._heap[0][3].event_id in self.cancelled_event_ids:
            heapq.heappop(self._heap)
        return len(self._heap) == 0


def load_schedule_for_disruption(config: DisruptionConfig) -> Tuple[str, str, List[ScheduledOperation]]:
    """Load validated Phase 11 GA, Phase 12 NSGA-II Pareto, or Phase 7 FCFS schedule."""
    if config.schedule_source == "phase11_ga":
        payload = json.loads(config.phase11_best_schedule_json.read_text(encoding="utf-8"))
        ops = [ScheduledOperation(**row) for row in payload["operations"]]
        return ops[0].schedule_id, "PHASE11_GA", ops

    if config.schedule_source == "phase12_pareto":
        payload = json.loads(config.phase12_pareto_json.read_text(encoding="utf-8"))
        matches = [s for s in payload["solutions"] if s["solution_id"] == config.phase12_solution_id]
        target = matches[0] if matches else payload["solutions"][0]
        ops = [ScheduledOperation(**row) for row in target["operations"]]
        return target["solution_id"], "PHASE12_NSGA2", ops

    if config.schedule_source == "phase7_fcfs":
        res = run_single_schedule(
            SchedulingConfig(
                dataset_version=config.dataset_version,
                algorithm="FCFS",
                scenario_id=config.scenario_id,
                processed_dir=config.processed_dir,
                graph_json_path=config.graph_json_path,
                schema_dir=config.schema_dir,
                generate_gantt=False,
            )
        )
        built: BuiltSchedule = res["built_schedule"]
        return built.schedule_id, built.algorithm, built.operations

    raise ValueError(f"Unsupported schedule_source: {config.schedule_source!r}")
