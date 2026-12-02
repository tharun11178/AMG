"""Tracks planned vs actual execution per operation and classifies direct vs indirect impacts."""

from typing import Any, Dict, List, Set

from src.disruptions.disruption_detector import DisruptionDetector

_TOL = 1e-3


def build_affected_operations(
    baseline_records: List[Dict[str, Any]],
    disrupted_records: List[Dict[str, Any]],
    predecessors: Dict[str, Set[str]],
    detector: DisruptionDetector,
) -> List[Dict[str, Any]]:
    """Compare baseline vs disrupted operation timings & attribute direct vs indirect impact."""
    base_by_op = {r["operation_id"]: r for r in baseline_records}
    disr_by_op = {r["operation_id"]: r for r in disrupted_records}

    # First pass: compute delays for every operation
    op_delays: Dict[str, float] = {}
    for op_id, dr in disr_by_op.items():
        br = base_by_op[op_id]
        op_delays[op_id] = round(float(dr["actual_completion"]) - float(br["actual_completion"]), 4)

    rows: List[Dict[str, Any]] = []
    for op_id in sorted(disr_by_op.keys()):
        br = base_by_op[op_id]
        dr = disr_by_op[op_id]

        b_start = float(br["actual_start"])
        b_end = float(br["actual_completion"])
        d_start = float(dr["actual_start"])
        d_end = float(dr["actual_completion"])

        start_delay = round(d_start - b_start, 4)
        end_delay = round(d_end - b_end, 4)
        wait_delta = round(float(dr["waiting_time"]) - float(br["waiting_time"]), 4)
        was_interrupted = int(dr.get("preemption_count", 0)) > 0 or op_id in detector.directly_affected_ops

        if abs(start_delay) <= _TOL and abs(end_delay) <= _TOL and not was_interrupted:
            impact_type = "UNAFFECTED"
            impact_source = "NONE"
            cause_event_ids = ""
        elif op_id in detector.directly_affected_ops:
            impact_type = "DIRECTLY_AFFECTED"
            impact_source = detector.direct_mechanisms.get(op_id, "DIRECT_DISRUPTION")
            cause_event_ids = ",".join(detector.directly_affected_ops[op_id])
        else:
            impact_type = "INDIRECTLY_AFFECTED"
            preds = predecessors.get(op_id, set())
            delayed_preds = [p for p in sorted(preds) if op_delays.get(p, 0.0) > _TOL]
            if delayed_preds:
                impact_source = f"PREDECESSOR_DELAY ({','.join(delayed_preds)})"
            else:
                impact_source = f"DOWNSTREAM_MACHINE_QUEUE ({dr['assigned_machine_id']})"
            cause_event_ids = ""

        rows.append(
            {
                "operation_id": op_id,
                "order_id": dr["order_id"],
                "planned_machine_id": br["assigned_machine_id"],
                "actual_machine_id": dr["assigned_machine_id"],
                "planned_start_time": round(float(br["planned_start"]), 4),
                "baseline_actual_start": b_start,
                "actual_start_time": d_start,
                "planned_end_time": round(float(br["planned_completion"]), 4),
                "baseline_actual_end": b_end,
                "actual_end_time": d_end,
                "start_delay": start_delay,
                "delay_duration": end_delay,
                "additional_waiting_time": wait_delta,
                "preemption_count": int(dr.get("preemption_count", 0)),
                "extra_processing_delay": float(dr.get("extra_delay_minutes", 0.0)),
                "impact_type": impact_type,
                "impact_source": impact_source,
                "trigger_event_ids": cause_event_ids,
            }
        )

    return rows
