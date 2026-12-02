"""Planned vs actual operation execution tracker."""

from typing import Any, Dict, List

from src.simulation.factory_state import FactoryState


def collect_execution_records(state: FactoryState) -> List[Dict[str, Any]]:
    """Build planned-vs-actual operation execution records from final FactoryState."""
    records: List[Dict[str, Any]] = []
    for op_id in sorted(state.operations):
        op = state.operations[op_id]
        start_dev = (
            round(float(op.actual_start_time) - op.planned_start_time, 4)
            if op.actual_start_time is not None
            else None
        )
        end_dev = (
            round(float(op.actual_end_time) - op.planned_end_time, 4)
            if op.actual_end_time is not None
            else None
        )
        records.append(
            {
                "simulation_id": state.simulation_id,
                "schedule_id": state.schedule_id,
                "operation_id": op.operation_id,
                "order_id": op.order_id,
                "assigned_machine_id": op.assigned_machine_id,
                "planned_start": op.planned_start_time,
                "actual_start": op.actual_start_time,
                "planned_completion": op.planned_end_time,
                "actual_completion": op.actual_end_time,
                "start_deviation": start_dev,
                "completion_deviation": end_dev,
                "processing_duration": op.processing_duration,
                "waiting_time": op.waiting_time,
                "execution_status": op.execution_status,
            }
        )
    return records
