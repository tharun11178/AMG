"""Unit tests for DisruptionEvent validation, generators, machine states, & deferral checks."""

import pytest

from src.disruptions.disruption_event import DisruptionEvent, InvalidDisruptionEventError
from src.disruptions.disruption_generator import (
    build_manual_disruptions,
    generate_random_disruptions,
)
from src.disruptions.disruption_scheduler import (
    DisruptableMachineState,
    InvalidMachineTransitionError,
)
from src.disruptions.material_shortage import find_operations_requiring_material
from src.disruptions.tool_failure import find_operations_requiring_tool


def test_disruption_event_validation_and_schema_mapping() -> None:
    ev = DisruptionEvent(
        event_id="E001",
        scenario_id="SC001",
        event_type="MACHINE_BREAKDOWN",
        machine_id="M01",
        event_start_time=120.0,
        event_duration=30.0,
        severity="HIGH",
    )
    assert ev.recovery_time == 150.0
    ev.validate_references({"M01", "M02"}, {"OP1"})
    schema_row = ev.to_machine_events_schema_dict()
    assert schema_row is not None and schema_row["event_type"] == "BREAKDOWN"

    # Reject negative time, non-positive duration, missing machine, unknown type, & bad reference
    with pytest.raises(InvalidDisruptionEventError):
        DisruptionEvent("E2", "SC001", "MACHINE_BREAKDOWN", -5.0, 10.0, machine_id="M01")
    with pytest.raises(InvalidDisruptionEventError):
        DisruptionEvent("E3", "SC001", "MACHINE_BREAKDOWN", 10.0, 0.0, machine_id="M01")
    with pytest.raises(InvalidDisruptionEventError):
        DisruptionEvent("E4", "SC001", "MACHINE_BREAKDOWN", 10.0, 10.0, machine_id=None)
    with pytest.raises(InvalidDisruptionEventError):
        DisruptionEvent("E5", "SC001", "BAD_EVENT_TYPE", 10.0, 10.0, machine_id="M01")
    with pytest.raises(InvalidDisruptionEventError):
        ev.validate_references({"M02"}, {"OP1"})


def test_manual_and_seeded_random_disruption_generation() -> None:
    manual = build_manual_disruptions(
        [{"event_type": "MAINTENANCE", "machine_id": "M02", "start_time": 50.0, "duration": 20.0}],
        valid_machines={"M01", "M02"},
        valid_operations={"OP1"},
    )
    assert len(manual) == 1 and manual[0].generation_method == "manual"

    r_a = generate_random_disruptions(4, "SC001", ["M01", "M02"], ["OP1", "OP2"], random_seed=42)
    r_b = generate_random_disruptions(4, "SC001", ["M01", "M02"], ["OP1", "OP2"], random_seed=42)
    assert [e.to_dict() for e in r_a] == [e.to_dict() for e in r_b]
    assert all(e.generation_method == "synthetic_random" for e in r_a)


def test_disruptable_machine_state_transitions_and_deferrals() -> None:
    st = DisruptableMachineState("M01")
    st.start_operation("OP1", 10.0, 40.0)
    preempted, worked = st.enter_outage(25.0, "OFFLINE", "E001")
    assert preempted == "OP1" and worked == 15.0 and st.current_status == "OFFLINE"

    # Cannot jump directly from OFFLINE -> BUSY
    with pytest.raises(InvalidMachineTransitionError):
        st.start_operation("OP2", 30.0, 50.0)

    st.start_recovery(50.0, "E001")
    assert st.current_status == "RECOVERING"
    resumed = st.complete_recovery(55.0, "E001")
    assert resumed == "OP1" and st.current_status == "IDLE"
    assert st.accumulated_busy_time == 15.0
    assert st.accumulated_downtime == 25.0
    assert st.accumulated_recovery_time == 5.0

    # Maintenance cycle
    st.enter_outage(60.0, "MAINTENANCE", "E002")
    assert st.current_status == "MAINTENANCE"
    st.complete_recovery(80.0, "E002")
    assert st.accumulated_maintenance_time == 20.0

    # Dependency lookups for documented deferred material/tool types
    ops = {"OP1": {"order_id": "O1", "required_tool_id": "T1"}, "OP2": {"order_id": "O2", "required_tool_id": "T2"}}
    orders = {"O1": {"product_id": "P1"}, "O2": {"product_id": "P2"}}
    prods = {"P1": {"material_id": "MAT1"}, "P2": {"material_id": "MAT2"}}
    assert find_operations_requiring_material("MAT1", ops, orders, prods) == ["OP1"]
    assert find_operations_requiring_tool("T2", ops) == ["OP2"]
