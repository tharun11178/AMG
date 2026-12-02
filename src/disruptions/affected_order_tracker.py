"""Tracks planned vs disrupted order completion times, tardiness, & affected op counts."""

from collections import defaultdict
from typing import Any, Dict, List

_TOL = 1e-3


def build_affected_orders(
    baseline_orders: Dict[str, Any],
    disrupted_orders: Dict[str, Any],
    affected_operations: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Compute per-order completion, tardiness, additional delay, and delivery status."""
    ops_by_order: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for op_row in affected_operations:
        ops_by_order[str(op_row["order_id"])].append(op_row)

    rows: List[Dict[str, Any]] = []
    for o_id in sorted(disrupted_orders.keys()):
        b_ord = baseline_orders[o_id]
        d_ord = disrupted_orders[o_id]

        b_comp = b_ord.order_completion_time
        d_comp = d_ord.order_completion_time
        due = float(d_ord.due_time)

        planned_tardiness = (
            round(max(0.0, float(b_comp) - due), 4) if b_comp is not None else None
        )
        disrupted_tardiness = (
            round(max(0.0, float(d_comp) - due), 4) if d_comp is not None else None
        )
        additional_delay = (
            round(float(d_comp) - float(b_comp), 4)
            if (b_comp is not None and d_comp is not None)
            else None
        )

        order_ops = ops_by_order.get(o_id, [])
        direct_cnt = sum(1 for r in order_ops if r["impact_type"] == "DIRECTLY_AFFECTED")
        indirect_cnt = sum(1 for r in order_ops if r["impact_type"] == "INDIRECTLY_AFFECTED")
        affected_cnt = direct_cnt + indirect_cnt

        if d_comp is None:
            delivery_status = "INCOMPLETE"
        elif disrupted_tardiness and disrupted_tardiness > _TOL:
            delivery_status = "LATE_TARDY"
        elif additional_delay and additional_delay > _TOL:
            delivery_status = "DELAYED_WITHIN_DUE"
        else:
            delivery_status = "ON_TIME_UNAFFECTED"

        rows.append(
            {
                "order_id": o_id,
                "release_time": float(d_ord.release_time),
                "due_time": due,
                "planned_completion_time": round(float(b_comp), 4) if b_comp is not None else None,
                "disrupted_completion_time": round(float(d_comp), 4) if d_comp is not None else None,
                "planned_tardiness": planned_tardiness,
                "disrupted_tardiness": disrupted_tardiness,
                "additional_delay": additional_delay,
                "total_operations": d_ord.total_operations,
                "affected_operations": affected_cnt,
                "directly_affected_operations": direct_cnt,
                "indirectly_affected_operations": indirect_cnt,
                "order_affected": affected_cnt > 0 or (additional_delay is not None and additional_delay > _TOL),
                "delivery_status": delivery_status,
            }
        )

    return rows
