"""Discrete-event Disruption Simulation Engine extending Phase 8 execution semantics."""

from typing import Any, Dict, List, Optional, Set, Tuple

from src.disruptions.affected_operation_tracker import build_affected_operations
from src.disruptions.affected_order_tracker import build_affected_orders
from src.disruptions.disruption_config import (
    DEFERRED_EVENT_TYPES,
    DisruptionConfig,
)
from src.disruptions.disruption_detector import DisruptionDetector
from src.disruptions.disruption_event import DisruptionEvent
from src.disruptions.disruption_scheduler import (
    DisruptableMachineState,
    DisruptionEventQueue,
    EVENT_MACHINE_BREAKDOWN,
    EVENT_MACHINE_DOWNTIME_END,
    EVENT_MACHINE_DOWNTIME_START,
    EVENT_MACHINE_RECOVERY_COMPLETE,
    EVENT_MACHINE_RECOVERY_START,
    EVENT_MAINTENANCE_END,
    EVENT_MAINTENANCE_START,
    EVENT_PROCESSING_DELAY,
)
from src.disruptions.impact_analyzer import compute_disruption_impact
from src.disruptions.material_shortage import DeferredDisruptionSupportError
from src.scheduling.schedule_builder import ScheduledOperation
from src.scheduling.schedule_validator import validate_schedule
from src.simulation.event_queue import (
    EVENT_MACHINE_IDLE,
    EVENT_OPERATION_COMPLETE,
    EVENT_OPERATION_START,
    EVENT_ORDER_COMPLETE,
    EVENT_ORDER_RELEASE,
    SimulationEvent,
)
from src.simulation.execution_tracker import collect_execution_records
from src.simulation.factory_state import FactoryState
from src.simulation.operation_state import OperationState
from src.simulation.order_state import OrderState
from src.simulation.simulation_clock import SimulationClock
from src.simulation.simulation_engine import simulate_schedule
from src.simulation.simulation_logger import SimulationLogger
from src.simulation.simulation_metrics import compute_simulation_metrics

_EPS = 1e-7


class DisruptionSimulationRunner:
    """Discrete-event simulator supporting machine outages, maintenance, processing delays, & policies."""

    def __init__(
        self,
        simulation_id: str,
        schedule_id: str,
        scenario_id: str,
        algorithm: str,
        scheduled_operations: List[ScheduledOperation],
        machines: Dict[str, Dict[str, Any]],
        orders: Dict[str, Dict[str, Any]],
        operations: Dict[str, Dict[str, Any]],
        precedence_edges: List[Tuple[str, str]],
        compatibility_sets: Dict[str, Set[str]],
        disruptions: List[DisruptionEvent],
        config: DisruptionConfig,
    ) -> None:
        val_report = validate_schedule(
            schedule_id=schedule_id,
            algorithm=algorithm,
            scheduled_operations=scheduled_operations,
            machines=machines,
            orders=orders,
            operations=operations,
            precedence_edges=precedence_edges,
            compatibility_map=compatibility_sets,
        )
        if not val_report.is_feasible:
            raise ValueError(f"Cannot simulate infeasible schedule {schedule_id}: {val_report.errors}")

        for ev in disruptions:
            if ev.event_type in DEFERRED_EVENT_TYPES:
                raise DeferredDisruptionSupportError(
                    f"Disruption {ev.event_id} ({ev.event_type}) is explicitly deferred because V1 schema lacks stock/replacement latency tables."
                )
            ev.validate_references(set(machines.keys()), set(operations.keys()))

        self.config = config
        self.algorithm = algorithm
        self.validation_report = val_report
        self.disruptions = list(disruptions)
        self.detector = DisruptionDetector(self.disruptions)

        clock = SimulationClock(start_time=0.0)
        self.queue = DisruptionEventQueue()
        machine_states: Dict[str, Any] = {
            m_id: DisruptableMachineState(machine_id=m_id) for m_id in sorted(machines)
        }

        ops_per_order: Dict[str, int] = {}
        for op in operations.values():
            oid = str(op["order_id"])
            ops_per_order[oid] = ops_per_order.get(oid, 0) + 1

        order_states = {
            o_id: OrderState(
                order_id=o_id,
                release_time=float(o["release_time"]),
                due_time=float(o["due_time"]),
                total_operations=ops_per_order.get(o_id, 0),
            )
            for o_id, o in sorted(orders.items())
        }

        op_states = {
            item.operation_id: OperationState(
                operation_id=item.operation_id,
                order_id=item.order_id,
                assigned_machine_id=item.machine_id,
                planned_start_time=float(item.start_time),
                planned_end_time=float(item.end_time),
            )
            for item in scheduled_operations
        }

        preds: Dict[str, Set[str]] = {op_id: set() for op_id in operations}
        succs: Dict[str, Set[str]] = {op_id: set() for op_id in operations}
        for p, s in precedence_edges:
            if p in preds and s in preds:
                preds[s].add(p)
                succs[p].add(s)

        self.state = FactoryState(
            simulation_id=simulation_id,
            schedule_id=schedule_id,
            scenario_id=scenario_id,
            clock=clock,
            event_queue=self.queue,  # type: ignore[arg-type]
            machines=machine_states,
            operations=op_states,
            orders=order_states,
            predecessors=preds,
            successors=succs,
            simulation_status="RUNNING",
        )
        self.logger = SimulationLogger(simulation_id=simulation_id)

        # Execution tracking extensions for preemption, delays, and cancellation
        self.planned_durations: Dict[str, float] = {
            op_id: round(op.planned_end_time - op.planned_start_time, 4) for op_id, op in op_states.items()
        }
        self.remaining_durations: Dict[str, float] = dict(self.planned_durations)
        self.first_start_times: Dict[str, float] = {}
        self.segment_start_times: Dict[str, float] = {}
        self.accumulated_work_times: Dict[str, float] = {op_id: 0.0 for op_id in op_states}
        self.preemption_counts: Dict[str, int] = {op_id: 0 for op_id in op_states}
        self.extra_delay_minutes: Dict[str, float] = {op_id: 0.0 for op_id in op_states}
        self.active_completion_event_ids: Dict[str, str] = {}
        self.queued_start_ops: Set[str] = set()
        self.preempted_op_by_machine: Dict[str, Optional[str]] = {m_id: None for m_id in machines}
        self.active_outage_windows: Dict[str, List[Tuple[float, float, str]]] = {m_id: [] for m_id in machines}

    def run(self) -> Dict[str, Any]:
        self.logger.log(
            timestamp=0.0,
            event_type="DISRUPTED_SIMULATION_STARTED",
            description=(
                f"Disrupted simulation started (policy={self.config.interruption_policy}, "
                f"disruptions={len(self.disruptions)})."
            ),
            state_changes="Simulation: INITIALIZED -> RUNNING",
        )
        self._seed_initial_events()

        while not self.queue.is_empty():
            event = self.queue.pop()
            self._process_event(event)

        if not self.state.is_all_operations_completed():
            incomplete = sorted(set(self.state.operations) - self.state.completed_operations)
            raise RuntimeError(f"Disrupted simulation ended with incomplete operations: {incomplete}")

        horizon = round(max((float(op.actual_end_time or 0.0) for op in self.state.operations.values()), default=0.0), 4)
        for m_state in self.state.machines.values():
            m_state.finalize_at(horizon)

        self.state.simulation_status = "COMPLETED"
        self.logger.log(
            timestamp=self.state.clock.current_time,
            event_type="DISRUPTED_SIMULATION_COMPLETED",
            description=f"All {len(self.state.operations)} operations completed at horizon={horizon} min.",
            state_changes="Simulation: RUNNING -> COMPLETED",
        )

        # Synchronize true first start_time and waiting_time on OperationState, then reuse Phase 8 tracker
        for op_id in sorted(self.state.operations):
            op = self.state.operations[op_id]
            start_t = self.first_start_times.get(op_id, op.actual_start_time)
            if start_t is not None and op.ready_time is not None:
                op.waiting_time = round(max(0.0, float(start_t) - float(op.ready_time)), 4)
            op.actual_start_time = start_t

        exec_records = collect_execution_records(self.state)
        for rec in exec_records:
            op_id = rec["operation_id"]
            st_t = rec["actual_start"]
            en_t = rec["actual_completion"]
            rec["scenario_id"] = self.state.scenario_id
            rec["active_work_duration"] = round(self.accumulated_work_times[op_id], 4)
            rec["elapsed_span_duration"] = (
                round(float(en_t) - float(st_t), 4) if (st_t is not None and en_t is not None) else 0.0
            )
            rec["preemption_count"] = self.preemption_counts[op_id]
            rec["extra_delay_minutes"] = self.extra_delay_minutes[op_id]

        metrics = compute_simulation_metrics(self.state, algorithm=self.algorithm, execution_records=exec_records)
        machine_history = [
            entry
            for m_id in sorted(self.state.machines)
            for entry in self.state.machines[m_id].history
        ]
        return {
            "factory_state": self.state,
            "validation_report": self.validation_report,
            "execution_records": exec_records,
            "metrics": metrics,
            "logs": self.logger.to_dicts(),
            "machine_state_history": machine_history,
            "detector_snapshot": self.detector.snapshot(),
        }

    def _seed_initial_events(self) -> None:
        for order_id in sorted(self.state.orders):
            order = self.state.orders[order_id]
            self.queue.push(
                SimulationEvent(
                    event_id=self.queue.next_event_id(),
                    event_type=EVENT_ORDER_RELEASE,
                    simulation_time=order.release_time,
                    related_order_id=order_id,
                    metadata={"due_time": order.due_time},
                )
            )
        for ev in self.disruptions:
            q_type = self._map_disruption_queue_type(ev.event_type)
            self.queue.push(
                SimulationEvent(
                    event_id=f"DISR-{ev.event_id}",
                    event_type=q_type,
                    simulation_time=ev.event_start_time,
                    related_machine_id=ev.machine_id,
                    related_operation_id=ev.operation_id,
                    metadata={"disruption_event": ev},
                )
            )

    @staticmethod
    def _map_disruption_queue_type(event_type: str) -> str:
        mapping = {
            "MACHINE_BREAKDOWN": EVENT_MACHINE_BREAKDOWN,
            "MACHINE_DOWNTIME": EVENT_MACHINE_DOWNTIME_START,
            "MAINTENANCE": EVENT_MAINTENANCE_START,
            "PROCESSING_DELAY": EVENT_PROCESSING_DELAY,
        }
        if event_type not in mapping:
            raise ValueError(f"Unsupported disruption type for simulation: {event_type!r}")
        return mapping[event_type]

    def _process_event(self, event: SimulationEvent) -> None:
        self.state.clock.advance_to(event.simulation_time)
        t = self.state.clock.current_time
        etype = event.event_type

        if etype == EVENT_ORDER_RELEASE:
            self._handle_order_release(str(event.related_order_id), t)
        elif etype == EVENT_OPERATION_START:
            self._handle_operation_start(str(event.related_operation_id), t)
        elif etype == EVENT_OPERATION_COMPLETE:
            self._handle_operation_complete(str(event.related_operation_id), t)
        elif etype == EVENT_MACHINE_IDLE:
            self._handle_machine_idle(str(event.related_machine_id), t)
        elif etype == EVENT_ORDER_COMPLETE:
            self._handle_order_complete(str(event.related_order_id), t)
        elif etype in (EVENT_MACHINE_BREAKDOWN, EVENT_MACHINE_DOWNTIME_START, EVENT_MAINTENANCE_START):
            ev_obj: DisruptionEvent = event.metadata["disruption_event"]
            self._handle_machine_outage_start(ev_obj, t)
        elif etype == EVENT_MACHINE_RECOVERY_START:
            self._handle_recovery_start(str(event.related_machine_id), event.metadata["disruption_event"], t)
        elif etype in (EVENT_MACHINE_RECOVERY_COMPLETE, EVENT_MACHINE_DOWNTIME_END, EVENT_MAINTENANCE_END):
            self._handle_outage_end(str(event.related_machine_id), event.metadata["disruption_event"], t)
        elif etype == EVENT_PROCESSING_DELAY:
            self._handle_processing_delay(event.metadata["disruption_event"], t)
        else:
            raise ValueError(f"Unknown simulation event type: {etype!r}")

    def _is_order_released(self, order_id: str) -> bool:
        return self.state.orders[order_id].order_status in ("RELEASED", "IN_PROGRESS", "COMPLETED")

    def _are_predecessors_completed(self, op_id: str) -> bool:
        return self.state.predecessors.get(op_id, set()).issubset(self.state.completed_operations)

    def _enqueue_start_if_needed(self, op: OperationState, trigger_time: float) -> None:
        if op.operation_id in self.queued_start_ops or op.execution_status in ("RUNNING", "COMPLETED"):
            return
        self.queued_start_ops.add(op.operation_id)
        self.queue.push(
            SimulationEvent(
                event_id=self.queue.next_event_id(),
                event_type=EVENT_OPERATION_START,
                simulation_time=trigger_time,
                related_machine_id=op.assigned_machine_id,
                related_operation_id=op.operation_id,
                related_order_id=op.order_id,
            )
        )

    def _refresh_ready_operations(self, current_time: float) -> None:
        for op_id in sorted(self.state.operations):
            op = self.state.operations[op_id]
            if op.execution_status in ("RUNNING", "COMPLETED"):
                continue
            if self._is_order_released(op.order_id) and self._are_predecessors_completed(op_id):
                if op.execution_status == "PENDING":
                    op.mark_ready(current_time)
                self._enqueue_start_if_needed(op, max(current_time, op.planned_start_time))

    def _handle_order_release(self, order_id: str, t: float) -> None:
        order = self.state.orders[order_id]
        order.release()
        self.logger.log(
            timestamp=t,
            event_type="ORDER_RELEASED",
            order_id=order_id,
            description=f"Order {order_id} released.",
            state_changes=f"Order {order_id}: PENDING -> RELEASED",
        )
        self._refresh_ready_operations(t)

    def _handle_operation_start(self, op_id: str, t: float) -> None:
        op = self.state.operations[op_id]
        self.queued_start_ops.discard(op_id)
        if op.execution_status in ("RUNNING", "COMPLETED"):
            return

        machine = self.state.machines[op.assigned_machine_id]
        if (
            not self._is_order_released(op.order_id)
            or not self._are_predecessors_completed(op_id)
            or machine.current_status != "IDLE"
            or t + _EPS < op.planned_start_time
        ):
            op.mark_blocked()
            if machine.current_status in ("OFFLINE", "MAINTENANCE", "RECOVERING") and machine.active_disruption_id:
                self.detector.mark_directly_affected(
                    op_id, machine.active_disruption_id, f"MACHINE_{machine.current_status}"
                )
            return

        duration = round(self.remaining_durations[op_id], 4)
        completion_time = round(t + duration, 4)

        op.start_execution(t)
        if op_id not in self.first_start_times:
            self.first_start_times[op_id] = t
        self.segment_start_times[op_id] = t
        self.state.orders[op.order_id].mark_in_progress()
        machine.start_operation(op_id, t, completion_time)
        self.state.active_operations.add(op_id)

        self.logger.log(
            timestamp=t,
            event_type="OPERATION_STARTED",
            machine_id=op.assigned_machine_id,
            operation_id=op_id,
            order_id=op.order_id,
            description=f"Operation {op_id} started/resumed on {op.assigned_machine_id} (rem={duration} min, end={completion_time}).",
            state_changes=f"Op {op_id} -> RUNNING; Machine {op.assigned_machine_id}: IDLE -> BUSY",
        )

        comp_evt_id = self.queue.next_event_id()
        self.active_completion_event_ids[op_id] = comp_evt_id
        self.queue.push(
            SimulationEvent(
                event_id=comp_evt_id,
                event_type=EVENT_OPERATION_COMPLETE,
                simulation_time=completion_time,
                related_machine_id=op.assigned_machine_id,
                related_operation_id=op_id,
                related_order_id=op.order_id,
            )
        )

    def _handle_operation_complete(self, op_id: str, t: float) -> None:
        op = self.state.operations[op_id]
        seg_start = self.segment_start_times.get(op_id, t)
        self.accumulated_work_times[op_id] = round(self.accumulated_work_times[op_id] + max(0.0, t - seg_start), 4)
        self.remaining_durations[op_id] = 0.0
        self.active_completion_event_ids.pop(op_id, None)

        op.complete_execution(t)
        self.state.active_operations.discard(op_id)
        self.state.completed_operations.add(op_id)

        machine = self.state.machines[op.assigned_machine_id]
        machine.complete_operation(op_id, t)

        self.logger.log(
            timestamp=t,
            event_type="OPERATION_COMPLETED",
            machine_id=op.assigned_machine_id,
            operation_id=op_id,
            order_id=op.order_id,
            description=f"Operation {op_id} completed on {op.assigned_machine_id} at t={t}.",
            state_changes=f"Op {op_id}: RUNNING -> COMPLETED; Machine {op.assigned_machine_id}: BUSY -> IDLE",
        )

        self.queue.push(
            SimulationEvent(
                event_id=self.queue.next_event_id(),
                event_type=EVENT_MACHINE_IDLE,
                simulation_time=t,
                related_machine_id=op.assigned_machine_id,
                related_operation_id=op_id,
            )
        )

        order = self.state.orders[op.order_id]
        if order.record_operation_completed(t):
            self.queue.push(
                SimulationEvent(
                    event_id=self.queue.next_event_id(),
                    event_type=EVENT_ORDER_COMPLETE,
                    simulation_time=t,
                    related_order_id=op.order_id,
                )
            )
        self._refresh_ready_operations(t)

    def _handle_machine_idle(self, machine_id: str, t: float) -> None:
        machine: DisruptableMachineState = self.state.machines[machine_id]
        # Execute any non-preemptive or queued outage deferred until machine freed
        if machine.current_status == "IDLE" and machine.deferred_disruptions:
            next_ev = machine.deferred_disruptions.pop(0)
            self._activate_machine_outage(machine, next_ev, t)
            return

        if machine.current_status != "IDLE":
            return

        # Priority 1: Resume an interrupted/preempted operation on this machine
        resumed_op_id = self.preempted_op_by_machine.get(machine_id)
        if resumed_op_id is not None:
            self.preempted_op_by_machine[machine_id] = None
            op = self.state.operations[resumed_op_id]
            self._enqueue_start_if_needed(op, t)
            return

        # Priority 2: Start eligible READY/BLOCKED operations waiting on this machine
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
            self._enqueue_start_if_needed(next_op, max(t, next_op.planned_start_time))

    def _handle_machine_outage_start(self, ev: DisruptionEvent, t: float) -> None:
        machine: DisruptableMachineState = self.state.machines[str(ev.machine_id)]
        policy = self.config.interruption_policy

        # If machine is already in an outage state, queue overlapping outage cleanly
        if machine.current_status in ("OFFLINE", "MAINTENANCE", "RECOVERING"):
            machine.deferred_disruptions.append(ev)
            self.detector.register_event_detected(ev.event_id)
            self.logger.log(
                timestamp=t,
                event_type=f"{ev.event_type}_DEFERRED_OVERLAP",
                machine_id=machine.machine_id,
                description=f"Outage {ev.event_id} queued behind active outage on {machine.machine_id}.",
                state_changes=f"Disruption {ev.event_id}: SCHEDULED -> DEFERRED_QUEUE",
            )
            return

        # Under NON_PREEMPTIVE policy, do not interrupt an active operation
        if machine.current_status == "BUSY" and policy == "NON_PREEMPTIVE":
            machine.deferred_disruptions.append(ev)
            self.detector.register_event_detected(ev.event_id)
            self.logger.log(
                timestamp=t,
                event_type=f"{ev.event_type}_DEFERRED_NON_PREEMPTIVE",
                machine_id=machine.machine_id,
                operation_id=machine.current_operation_id,
                description=(
                    f"{ev.event_type} ({ev.event_id}) detected at t={t}; running op {machine.current_operation_id} "
                    "allowed to finish under NON_PREEMPTIVE policy."
                ),
                state_changes=f"Disruption {ev.event_id}: SCHEDULED -> DEFERRED_NON_PREEMPTIVE",
            )
            return

        self._activate_machine_outage(machine, ev, t)

    def _activate_machine_outage(
        self,
        machine: DisruptableMachineState,
        ev: DisruptionEvent,
        t: float,
    ) -> None:
        self.detector.register_event_detected(ev.event_id)
        target_status = "MAINTENANCE" if ev.event_type == "MAINTENANCE" else "OFFLINE"
        is_restart = self.config.interruption_policy == "RESTART"

        preempted_op, worked = machine.enter_outage(
            timestamp=t,
            target_status=target_status,
            disruption_id=ev.event_id,
            count_preempted_work_as_rework=is_restart,
        )

        if preempted_op:
            old_comp_id = self.active_completion_event_ids.pop(preempted_op, None)
            if old_comp_id:
                self.queue.cancel(old_comp_id)
            op = self.state.operations[preempted_op]
            self.state.active_operations.discard(preempted_op)
            self.accumulated_work_times[preempted_op] = round(self.accumulated_work_times[preempted_op] + worked, 4)
            self.preemption_counts[preempted_op] += 1

            if is_restart:
                self.remaining_durations[preempted_op] = round(
                    self.planned_durations[preempted_op] + self.extra_delay_minutes[preempted_op], 4
                )
            else:
                self.remaining_durations[preempted_op] = round(max(0.01, self.remaining_durations[preempted_op] - worked), 4)

            op.execution_status = "BLOCKED"
            self.preempted_op_by_machine[machine.machine_id] = preempted_op
            self.detector.mark_directly_affected(preempted_op, ev.event_id, f"{ev.event_type}_INTERRUPTED")

        # Partition duration into outage + optional RECOVERING step
        prep = round(ev.event_duration * self.config.recovery_prep_ratio, 4) if ev.event_duration >= 5.0 else 0.0
        recovery_start_t = round(t + ev.event_duration - prep, 4)
        recovery_end_t = round(t + ev.event_duration, 4)
        self.active_outage_windows[machine.machine_id].append((t, recovery_end_t, ev.event_id))

        if prep > 0.0:
            self.queue.push(
                SimulationEvent(
                    event_id=self.queue.next_event_id(),
                    event_type=EVENT_MACHINE_RECOVERY_START,
                    simulation_time=recovery_start_t,
                    related_machine_id=machine.machine_id,
                    metadata={"disruption_event": ev},
                )
            )
        end_evt_type = {
            "MACHINE_BREAKDOWN": EVENT_MACHINE_RECOVERY_COMPLETE,
            "MACHINE_DOWNTIME": EVENT_MACHINE_DOWNTIME_END,
            "MAINTENANCE": EVENT_MAINTENANCE_END,
        }[ev.event_type]
        self.queue.push(
            SimulationEvent(
                event_id=self.queue.next_event_id(),
                event_type=end_evt_type,
                simulation_time=recovery_end_t,
                related_machine_id=machine.machine_id,
                metadata={"disruption_event": ev},
            )
        )
        self.logger.log(
            timestamp=t,
            event_type=f"{ev.event_type}_ACTIVE",
            machine_id=machine.machine_id,
            operation_id=preempted_op,
            description=(
                f"{ev.event_type} ({ev.event_id}) active on {machine.machine_id}: status={target_status}, "
                f"recovery_at={recovery_end_t} min, policy={self.config.interruption_policy}."
            ),
            state_changes=f"Machine {machine.machine_id} -> {target_status}",
        )

    def _handle_recovery_start(self, machine_id: str, ev: DisruptionEvent, t: float) -> None:
        machine: DisruptableMachineState = self.state.machines[machine_id]
        if machine.active_disruption_id != ev.event_id:
            return
        machine.start_recovery(t, disruption_id=ev.event_id)
        self.logger.log(
            timestamp=t,
            event_type="MACHINE_RECOVERY_STARTED",
            machine_id=machine_id,
            description=f"{machine_id} entered RECOVERING state for {ev.event_id}.",
            state_changes=f"Machine {machine_id} -> RECOVERING",
        )

    def _handle_outage_end(self, machine_id: str, ev: DisruptionEvent, t: float) -> None:
        machine: DisruptableMachineState = self.state.machines[machine_id]
        if machine.active_disruption_id != ev.event_id:
            return
        machine.complete_recovery(t, disruption_id=ev.event_id)
        self.detector.register_event_recovered(ev.event_id, t)
        self.logger.log(
            timestamp=t,
            event_type="MACHINE_RECOVERED",
            machine_id=machine_id,
            description=f"{machine_id} recovered from {ev.event_id} and returned IDLE.",
            state_changes=f"Machine {machine_id} -> IDLE",
        )
        self.queue.push(
            SimulationEvent(
                event_id=self.queue.next_event_id(),
                event_type=EVENT_MACHINE_IDLE,
                simulation_time=t,
                related_machine_id=machine_id,
            )
        )

    def _handle_processing_delay(self, ev: DisruptionEvent, t: float) -> None:
        op_id = str(ev.operation_id)
        delay = float(ev.event_duration)
        self.detector.register_event_detected(ev.event_id)
        self.detector.mark_processing_delay(op_id, ev.event_id)
        self.extra_delay_minutes[op_id] = round(self.extra_delay_minutes[op_id] + delay, 4)

        op = self.state.operations[op_id]
        if op.execution_status == "RUNNING":
            self.remaining_durations[op_id] = round(self.remaining_durations[op_id] + delay, 4)
            old_comp_id = self.active_completion_event_ids.pop(op_id, None)
            if old_comp_id:
                self.queue.cancel(old_comp_id)
            machine = self.state.machines[op.assigned_machine_id]
            new_end = round(float(machine.busy_until or t) + delay, 4)
            machine.busy_until = new_end
            new_comp_id = self.queue.next_event_id()
            self.active_completion_event_ids[op_id] = new_comp_id
            self.queue.push(
                SimulationEvent(
                    event_id=new_comp_id,
                    event_type=EVENT_OPERATION_COMPLETE,
                    simulation_time=new_end,
                    related_machine_id=op.assigned_machine_id,
                    related_operation_id=op_id,
                    related_order_id=op.order_id,
                )
            )
        else:
            self.remaining_durations[op_id] = round(self.remaining_durations[op_id] + delay, 4)

        self.detector.register_event_recovered(ev.event_id, t + delay)
        self.logger.log(
            timestamp=t,
            event_type="PROCESSING_DELAY_APPLIED",
            machine_id=op.assigned_machine_id,
            operation_id=op_id,
            order_id=op.order_id,
            description=f"Processing delay (+{delay} min) applied to {op_id} (status={op.execution_status}).",
            state_changes=f"Op {op_id} duration +{delay} min",
        )

    def _handle_order_complete(self, order_id: str, t: float) -> None:
        self.logger.log(
            timestamp=t,
            event_type="ORDER_COMPLETED",
            order_id=order_id,
            description=f"Order {order_id} completed at t={t}.",
            state_changes=f"Order {order_id}: IN_PROGRESS -> COMPLETED",
        )


def simulate_normal_vs_disrupted(
    experiment_id: str,
    schedule_id: str,
    scenario_id: str,
    algorithm: str,
    scheduled_operations: List[ScheduledOperation],
    machines: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
    operations: Dict[str, Dict[str, Any]],
    precedence_edges: List[Tuple[str, str]],
    compatibility_sets: Dict[str, Set[str]],
    disruptions: List[DisruptionEvent],
    config: DisruptionConfig,
) -> Dict[str, Any]:
    """Run identical baseline normal simulation & disrupted simulation, returning complete impact analysis."""
    baseline_res = simulate_schedule(
        simulation_id=f"{experiment_id}_NORM",
        schedule_id=schedule_id,
        scenario_id=scenario_id,
        algorithm=algorithm,
        scheduled_operations=scheduled_operations,
        machines=machines,
        orders=orders,
        operations=operations,
        precedence_edges=precedence_edges,
        compatibility_sets=compatibility_sets,
        random_seed=config.random_seed,
    )

    runner = DisruptionSimulationRunner(
        simulation_id=f"{experiment_id}_DISR",
        schedule_id=schedule_id,
        scenario_id=scenario_id,
        algorithm=algorithm,
        scheduled_operations=scheduled_operations,
        machines=machines,
        orders=orders,
        operations=operations,
        precedence_edges=precedence_edges,
        compatibility_sets=compatibility_sets,
        disruptions=disruptions,
        config=config,
    )
    disrupted_res = runner.run()

    affected_ops = build_affected_operations(
        baseline_records=baseline_res["execution_records"],
        disrupted_records=disrupted_res["execution_records"],
        predecessors=disrupted_res["factory_state"].predecessors,
        detector=runner.detector,
    )
    affected_orders = build_affected_orders(
        baseline_orders=baseline_res["factory_state"].orders,
        disrupted_orders=disrupted_res["factory_state"].orders,
        affected_operations=affected_ops,
    )
    impact = compute_disruption_impact(
        experiment_id=experiment_id,
        schedule_id=schedule_id,
        schedule_source=config.schedule_source,
        interruption_policy=config.interruption_policy,
        baseline_result=baseline_res,
        disrupted_result=disrupted_res,
        affected_operations=affected_ops,
        affected_orders=affected_orders,
        machines_meta=machines,
    )

    return {
        "experiment_id": experiment_id,
        "config": config.to_dict(),
        "disruptions": disruptions,
        "baseline_result": baseline_res,
        "disrupted_result": disrupted_res,
        "affected_operations": affected_ops,
        "affected_orders": affected_orders,
        "impact_metrics": impact,
    }
