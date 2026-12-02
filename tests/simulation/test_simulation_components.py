"""Unit tests for Phase 8 clock, event queue, state machines, and hand-designed schedule execution."""

import pytest

from src.scheduling.schedule_builder import ScheduledOperation
from src.simulation.event_queue import (
    EVENT_MACHINE_IDLE,
    EVENT_OPERATION_COMPLETE,
    EVENT_OPERATION_START,
    EVENT_ORDER_COMPLETE,
    EVENT_ORDER_RELEASE,
    EventQueue,
    SimulationEvent,
)
from src.simulation.machine_state import MachineState
from src.simulation.operation_state import OperationState
from src.simulation.order_state import OrderState
from src.simulation.simulation_clock import SimulationClock
from src.simulation.simulation_engine import simulate_schedule


def test_simulation_clock_prevents_backward_movement() -> None:
    clock = SimulationClock(start_time=0.0)
    assert clock.advance_to(25.0) == 25.0
    assert clock.advance_to(25.0) == 25.0
    with pytest.raises(ValueError, match="Invalid backward clock movement"):
        clock.advance_to(10.0)


def test_event_queue_chronological_and_simultaneous_priority() -> None:
    q = EventQueue()
    # Push out of order at t=50 and t=10
    q.push(SimulationEvent(q.next_event_id(), EVENT_OPERATION_START, 50.0, related_operation_id="OP2"))
    q.push(SimulationEvent(q.next_event_id(), EVENT_MACHINE_IDLE, 50.0, related_machine_id="M01"))
    q.push(SimulationEvent(q.next_event_id(), EVENT_OPERATION_COMPLETE, 50.0, related_operation_id="OP1"))
    q.push(SimulationEvent(q.next_event_id(), EVENT_ORDER_RELEASE, 10.0, related_order_id="O001"))

    popped = [q.pop().event_type for _ in range(4)]
    assert popped == [
        EVENT_ORDER_RELEASE,
        EVENT_OPERATION_COMPLETE,
        EVENT_MACHINE_IDLE,
        EVENT_OPERATION_START,
    ]


def test_machine_operation_and_order_state_transitions() -> None:
    m = MachineState("M01")
    m.start_operation("OP1", 0.0, 30.0)
    assert m.current_status == "BUSY"
    with pytest.raises(RuntimeError):
        m.start_operation("OP2", 10.0, 40.0)  # Overlap rejected
    m.complete_operation("OP1", 30.0)
    assert m.current_status == "IDLE"
    assert m.accumulated_busy_time == 30.0
    m.finalize_at(50.0)
    assert m.accumulated_idle_time == 20.0

    op = OperationState("OP1", "O001", "M01", 10.0, 40.0)
    op.mark_ready(0.0)
    op.start_execution(10.0)
    assert op.waiting_time == 10.0
    op.complete_execution(40.0)
    assert op.processing_duration == 30.0
    assert op.execution_status == "COMPLETED"

    order = OrderState("O001", release_time=0.0, due_time=50.0, total_operations=2)
    order.release()
    assert order.order_status == "RELEASED"
    assert order.record_operation_completed(20.0) is False
    assert order.order_status == "IN_PROGRESS"
    assert order.record_operation_completed(40.0) is True
    assert order.order_status == "COMPLETED"
    assert order.order_completion_time == 40.0


def test_hand_designed_schedule_execution_and_waiting_time() -> None:
    machines = {"M01": {"machine_id": "M01"}, "M02": {"machine_id": "M02"}}
    orders = {
        "O001": {"order_id": "O001", "release_time": 0.0, "due_time": 100.0},
        "O002": {"order_id": "O002", "release_time": 10.0, "due_time": 90.0},
    }
    operations = {
        "O001-01": {"operation_id": "O001-01", "order_id": "O001"},
        "O001-02": {"operation_id": "O001-02", "order_id": "O001"},
        "O002-01": {"operation_id": "O002-01", "order_id": "O002"},
    }
    edges = [("O001-01", "O001-02")]
    compat = {"O001-01": {"M01"}, "O001-02": {"M02"}, "O002-01": {"M01"}}

    sched_ops = [
        ScheduledOperation("SCH001", "SC001", "O001-01", "O001", "M01", 0.0, 40.0, 40.0, 5.0, "FCFS", "PLANNED", "observed_exact_pair", False),
        ScheduledOperation("SCH001", "SC001", "O002-01", "O002", "M01", 40.0, 70.0, 30.0, 5.0, "FCFS", "PLANNED", "observed_exact_pair", False),
        ScheduledOperation("SCH001", "SC001", "O001-02", "O001", "M02", 40.0, 65.0, 25.0, 5.0, "FCFS", "PLANNED", "observed_exact_pair", False),
    ]

    res = simulate_schedule(
        simulation_id="SIM001",
        schedule_id="SCH001",
        scenario_id="SC001",
        algorithm="FCFS",
        scheduled_operations=sched_ops,
        machines=machines,
        orders=orders,
        operations=operations,
        precedence_edges=edges,
        compatibility_sets=compat,
    )

    m = res["metrics"]
    state = res["factory_state"]
    assert state.simulation_status == "COMPLETED"
    assert m.makespan == 70.0
    assert m.operations_executed == 3
    assert m.orders_completed == 2
    assert m.throughput == 2
    assert m.total_tardiness == 0.0
    # O002-01 released at 10.0, waits on M01 until 40.0 -> waiting_time = 30.0
    assert state.operations["O002-01"].waiting_time == 30.0
    # Busy+Idle == Makespan (70.0) on both machines
    assert m.per_machine_busy_time["M01"] + m.per_machine_idle_time["M01"] == 70.0
    assert m.per_machine_busy_time["M02"] + m.per_machine_idle_time["M02"] == 70.0


def test_infeasible_schedule_rejected_before_simulation() -> None:
    machines = {"M01": {"machine_id": "M01"}}
    orders = {"O001": {"order_id": "O001", "release_time": 0.0, "due_time": 100.0}}
    operations = {"O001-01": {"operation_id": "O001-01", "order_id": "O001"}}
    compat = {"O001-01": set()}  # No compatible machine!
    sched_ops = [
        ScheduledOperation("SCH001", "SC001", "O001-01", "O001", "M01", 0.0, 20.0, 20.0, 5.0, "FCFS", "PLANNED", "observed_exact_pair", False)
    ]
    with pytest.raises(ValueError, match="Cannot simulate infeasible schedule"):
        simulate_schedule("SIM001", "SCH001", "SC001", "FCFS", sched_ops, machines, orders, operations, [], compat)
