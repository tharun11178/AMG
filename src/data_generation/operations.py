"""Synthetic manufacturing operation routing generator."""

from collections import defaultdict
import random
from typing import Any, Dict, List

# Phase 1 illustrative product routing templates (process sequences).
PRODUCT_ROUTING_TEMPLATES: Dict[str, List[str]] = {
    "PRD001": ["PRC001", "PRC002", "PRC004", "PRC005", "PRC006"],
    "PRD002": ["PRC001", "PRC003", "PRC004", "PRC006"],
    "PRD003": ["PRC001", "PRC002", "PRC004", "PRC003", "PRC005", "PRC006"],
    "PRD004": ["PRC001", "PRC003", "PRC004", "PRC006"],
    "PRD005": ["PRC001", "PRC003", "PRC002", "PRC004", "PRC005", "PRC006"],
}

_CORE_MACHINING_PROCESSES: List[str] = ["PRC002", "PRC003", "PRC004", "PRC005"]

_PROCESS_BASE_SETUP: Dict[str, float] = {
    "PRC001": 5.0,
    "PRC002": 12.0,
    "PRC003": 15.0,
    "PRC004": 8.0,
    "PRC005": 14.0,
    "PRC006": 4.0,
}


def _build_routing_for_product(
    product_id: str,
    product_complexity: int,
    min_ops: int,
    max_ops: int,
    rng: random.Random,
) -> List[str]:
    """Return a valid process sequence for a product within [min_ops, max_ops]."""
    if product_id in PRODUCT_ROUTING_TEMPLATES:
        route = list(PRODUCT_ROUTING_TEMPLATES[product_id])
        if min_ops <= len(route) <= max_ops:
            return route

    target_len = rng.randint(min_ops, max_ops)
    middle_count = max(1, target_len - 2)
    candidates = _CORE_MACHINING_PROCESSES if product_complexity >= 3 else ["PRC002", "PRC003", "PRC004"]
    middle = [rng.choice(candidates) for _ in range(middle_count)]
    middle.sort(key=lambda p: 1 if p == "PRC005" else 0)
    return ["PRC001", *middle, "PRC006"][:target_len]


def generate_operations(
    orders: List[Dict[str, Any]],
    products: List[Dict[str, Any]],
    tools: List[Dict[str, Any]],
    min_ops: int,
    max_ops: int,
    rng: random.Random,
) -> List[Dict[str, Any]]:
    """Generate operations records with valid foreign keys to orders, processes, and tools."""
    product_lookup = {str(p["product_id"]): p for p in products}
    tools_by_process: Dict[str, List[str]] = defaultdict(list)
    for tool in tools:
        tools_by_process[str(tool["compatible_process"])].append(str(tool["tool_id"]))

    rows: List[Dict[str, Any]] = []
    for order in orders:
        order_id = str(order["order_id"])
        product_id = str(order["product_id"])
        quantity = int(order["quantity"])
        prod_complexity = int(product_lookup[product_id]["complexity"])

        route = _build_routing_for_product(product_id, prod_complexity, min_ops, max_ops, rng)
        for seq_idx, process_id in enumerate(route, start=1):
            tool_choices = tools_by_process.get(process_id, [])
            required_tool_id = rng.choice(tool_choices) if tool_choices else None

            base_setup = _PROCESS_BASE_SETUP.get(process_id, 10.0)
            setup_time = round(base_setup * rng.uniform(0.8, 1.3), 1)

            if process_id in ("PRC001", "PRC006"):
                op_complexity = max(1, min(5, prod_complexity - 1))
            elif process_id == "PRC005":
                op_complexity = max(1, min(5, prod_complexity + 1))
            else:
                op_complexity = prod_complexity

            rows.append(
                {
                    "operation_id": f"{order_id}-{seq_idx:02d}",
                    "order_id": order_id,
                    "process_id": process_id,
                    "sequence_number": seq_idx,
                    "quantity": quantity,
                    "required_tool_id": required_tool_id,
                    "setup_time": setup_time,
                    "batch_size": quantity,
                    "operation_complexity": int(op_complexity),
                }
            )

    return rows
