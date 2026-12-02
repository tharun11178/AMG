"""Event processor handling normal discrete-event schedule execution."""

from typing import Set

from src.simulation.event_queue import (
    EVENT_MACHINE_IDLE,
    EVENT_OPERATION_COMPLETE,
    EVENT_OPERATION_START,
    EVENT_ORDER_COMPLETE,
    EVENT_ORDER_RELEASE,
    SimulationEvent,
)
from src.simulation.factory_state import FactoryState
from src.simulation.operation_state import OperationState
from src.simulation.simulation_logger import SimulationLogger

_EPS = 1e-7


class EventProcessor:
    """Processes chronological factory execution events and enforces eligibility rules."""

    def __init__(self, state: FactoryState, logger: SimulationLogger) -> None:
        self.state = state
        self.logger = logger
        self._queued_start_ops: Set[str] = set()

    def seed_initial_events(self) -> None:
        """Schedule initial ORDER_RELEASE events for all orders."""
        for order_id in sorted(self.state.orders):
            order = self.state.orders[order_id]
            self.state.event_queue.push(
                SimulationEvent(
                    event_id=self.state.event_queue.next_event_id(),
                    event_type=EVENT_ORDER_RELEASE,
                    simulation_time=order.release_time,
                    related_order_id=order_id,
                    metadata={"due_time": order.due_time},
                )
            )

    def process_event(self, event: SimulationEvent) -> None:
        """Dispatch one event after advancing the simulation clock."""
        self.state.clock.advance_to(event.simulation_time)
        t = self.state.clock.current_time

        if event.event_type == EVENT_ORDER_RELEASE:
            self._handle_order_release(str(event.related_order_id), t)
        elif event.event_type == EVENT_OPERATION_START:
            self._handle_operation_start(str(event.related_operation_id), t)
        elif event.event_type == EVENT_OPERATION_COMPLETE:
            self._handle_operation_complete(str(event.related_operation_id), t)
        elif event.event_type == EVENT_MACHINE_IDLE:
            self._handle_machine_idle(str(event.related_machine_id), t)
        elif event.event_type == EVENT_ORDER_COMPLETE:
            self._handle_order_complete(str(event.related_order_id), t)
        else:
            raise ValueError(f"Unsupported Phase 8 event_type: {event.event_type!r}")

    def _is_order_released(self, order_id: str) -> bool:
        return self.state.orders[order_id].order_status in ("RELEASED", "IN_PROGRESS", "COMPLETED")

    def _are_predecessors_completed(self, op_id: str) -> bool:
        preds = self.state.predecessors.get(op_id, set())
        return preds.issubset(self.state.completed_operations)

    def is_operation_eligible_to_start(self, op: OperationState, current_time: float) -> bool:
        """Verify all 5 Phase 8 operation eligibility conditions."""
        if op.execution_status in ("RUNNING", "COMPLETED"):
            return False
        if not self._is_order_released(op.order_id):
            return False
        if not self._are_predecessors_completed(op.operation_id):
            return False
        machine = self.state.machines[op.assigned_machine_id]
        if machine.current_status != "IDLE":
            return False
        if current_time + _EPS < op.planned_start_time:
            return False
        return True

    def _enqueue_start_if_needed(self, op: OperationState, trigger_time: float) -> None:
        if op.operation_id in self._queued_start_ops or op.execution_status in ("RUNNING", "COMPLETED"):
            return
        self._queued_start_ops.add(op.operation_id)
        self.state.event_queue.push(
            SimulationEvent(
                event_id=self.state.event_queue.next_event_id(),
                event_type=EVENT_OPERATION_START,
                simulation_time=trigger_time,
                related_machine_id=op.assigned_machine_id,
                related_operation_id=op.operation_id,
                related_order_id=op.order_id,
            )
        )

    def _refresh_ready_operations(self, current_time: float) -> None:
        """Promote eligible PENDING operations to READY and schedule OPERATION_START events."""
        for op_id in sorted(self.state.operations):
            op = self.state.operations[op_id]
            if op.execution_status in ("RUNNING", "COMPLETED"):
                continue
            if self._is_order_released(op.order_id) and self._are_predecessors_completed(op_id):
                if op.execution_status == "PENDING":
                    op.mark_ready(current_time)
                trigger_t = max(current_time, op.planned_start_time)
                self._enqueue_start_if_needed(op, trigger_t)

    def _handle_order_release(self, order_id: str, current_time: float) -> None:
        order = self.state.orders[order_id]
        order.release()
        self.logger.log(
            timestamp=current_time,
            event_type="ORDER_RELEASED",
            order_id=order_id,
            description=f"Order {order_id} released to factory floor (due={order.due_time} min).",
            state_changes=f"Order {order_id}: PENDING -> RELEASED",
        )
        self._refresh_ready_operations(current_time)

    def _handle_operation_start(self, op_id: str, current_time: float) -> None:
        op = self.state.operations[op_id]
        self._queued_start_ops.discard(op_id)
        if op.execution_status in ("RUNNING", "COMPLETED"):
            return

        if not self.is_operation_eligible_to_start(op, current_time):
            op.mark_blocked()
            return

        duration = round(op.planned_end_time - op.planned_start_time, 4)
        completion_time = round(current_time + duration, 4)

        op.start_execution(current_time)
        self.state.orders[op.order_id].mark_in_progress()
        machine = self.state.machines[op.assigned_machine_id]
        machine.start_operation(op_id, current_time, completion_time)
        self.state.active_operations.add(op_id)

        self.logger.log(
            timestamp=current_time,
            event_type="OPERATION_STARTED",
            machine_id=op.assigned_machine_id,
            operation_id=op_id,
            order_id=op.order_id,
            description=f"Operation {op_id} started on {op.assigned_machine_id} (planned_end={completion_time} min).",
            state_changes=f"Op {op_id}: READY -> RUNNING; Machine {op.assigned_machine_id}: IDLE -> BUSY",
        )

        self.state.event_queue.push(
            SimulationEvent(
                event_id=self.state.event_queue.next_event_id(),
                event_type=EVENT_OPERATION_COMPLETE,
                simulation_time=completion_time,
                related_machine_id=op.assigned_machine_id,
                related_operation_id=op_id,
                related_order_id=op.order_id,
            )
        )

    def _handle_operation_complete(self, op_id: str, current_time: float) -> None:
        op = self.state.operations[op_id]
        op.complete_execution(current_time)
        self.state.active_operations.discard(op_id)
        self.state.completed_operations.add(op_id)

        machine = self.state.machines[op.assigned_machine_id]
        machine.complete_operation(op_id, current_time)

        self.logger.log(
            timestamp=current_time,
            event_type="OPERATION_COMPLETED",
            machine_id=op.assigned_machine_id,
            operation_id=op_id,
            order_id=op.order_id,
            description=f"Operation {op_id} completed on {op.assigned_machine_id} (duration={op.processing_duration} min).",
            state_changes=f"Op {op_id}: RUNNING -> COMPLETED",
        )

        # Schedule MACHINE_IDLE event at current_time
        self.state.event_queue.push(
            SimulationEvent(
                event_id=self.state.event_queue.next_event_id(),
                event_type=EVENT_MACHINE_IDLE,
                simulation_time=current_time,
                related_machine_id=op.assigned_machine_id,
                related_operation_id=op_id,
            )
        )

        order = self.state.orders[op.order_id]
        if order.record_operation_completed(current_time):
            self.state.event_queue.push(
                SimulationEvent(
                    event_id=self.state.event_queue.next_event_id(),
                    event_type=EVENT_ORDER_COMPLETE,
                    simulation_time=current_time,
                    related_order_id=op.order_id,
                )
            )

        self._refresh_ready_operations(current_time)

    def _handle_machine_idle(self, machine_id: str, current_time: float) -> None:
        self.logger.log(
            timestamp=current_time,
            event_type="MACHINE_IDLE",
            machine_id=machine_id,
            description=f"Machine {machine_id} returned to IDLE.",
            state_changes=f"Machine {machine_id}: BUSY -> IDLE",
        )
        # Trigger any waiting READY/BLOCKED operations assigned to this newly freed machine
        waiting_ops = [
            op
            for op in self.state.operations.values()
            if op.assigned_machine_id == machine_id
            and op.execution_status in ("READY", "BLOCKED")
            and self._is_order_released(op.order_id)
            and self._are_predecessors_completed(op.operation_id)
        ]
        waiting_ops.sort(key=lambda o: (o.planned_start_time, o.operation_id))
        if waiting_ops:
            next_op = waiting_ops[0]
            self._enqueue_start_if_needed(next_op, max(current_time, next_op.planned_start_time))

    def _handle_order_complete(self, order_id: str, current_time: float) -> None:
        order = self.state.orders[order_id]
        self.logger.log(
            timestamp=current_time,
            event_type="ORDER_COMPLETED",
            order_id=order_id,
            description=f"Order {order_id} completed ({order.completed_operations}/{order.total_operations} ops).",
            state_changes=f"Order {order_id}: IN_PROGRESS -> COMPLETED",
        )
