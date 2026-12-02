"""Synthetic operation precedence DAG generator."""

from collections import defaultdict
from typing import Any, Dict, List


def generate_operation_precedence(
    operations: List[Dict[str, Any]],
    allow_branching: bool = False,
) -> List[Dict[str, str]]:
    """Generate acyclic precedence edges per order.

    Supports both strictly sequential chains (V1 baseline) and parallel
    diamond branching when allow_branching=True and len(ops) >= 5.
    """
    ops_by_order: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for op in operations:
        ops_by_order[str(op["order_id"])].append(op)

    edges: List[Dict[str, str]] = []
    for order_ops in ops_by_order.values():
        ordered = sorted(order_ops, key=lambda r: int(r["sequence_number"]))
        op_ids = [str(r["operation_id"]) for r in ordered]

        if len(op_ids) <= 1:
            continue

        if allow_branching and len(op_ids) >= 5:
            edges.append({"predecessor_operation_id": op_ids[0], "successor_operation_id": op_ids[1]})
            edges.append({"predecessor_operation_id": op_ids[0], "successor_operation_id": op_ids[2]})
            edges.append({"predecessor_operation_id": op_ids[1], "successor_operation_id": op_ids[3]})
            edges.append({"predecessor_operation_id": op_ids[2], "successor_operation_id": op_ids[3]})
            for idx in range(3, len(op_ids) - 1):
                edges.append(
                    {"predecessor_operation_id": op_ids[idx], "successor_operation_id": op_ids[idx + 1]}
                )
        else:
            for idx in range(len(op_ids) - 1):
                edges.append(
                    {"predecessor_operation_id": op_ids[idx], "successor_operation_id": op_ids[idx + 1]}
                )

    return edges
