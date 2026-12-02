"""Manufacturing Genome graph traversal helpers for Phase 14 disruption impact & repair."""

from collections import deque
from typing import Any, Dict, List, Set, Tuple

import networkx as nx

from src.manufacturing_genome.graph_schema import (
    NODE_TYPE_OPERATION,
    NODE_TYPE_ORDER,
    REL_CAN_RUN_ON,
    REL_CONTAINS,
    REL_NEXT_OPERATION,
    make_node_id,
)


def get_downstream_operations(
    graph: nx.DiGraph,
    operation_id: str,
    include_self: bool = True,
) -> Dict[str, int]:
    """Return {op_id: hop_distance} reachable via REL_NEXT_OPERATION from operation_id."""
    start_node = make_node_id(NODE_TYPE_OPERATION, operation_id)
    if start_node not in graph:
        return {operation_id: 0} if include_self else {}

    distances: Dict[str, int] = {}
    queue: deque = deque([(start_node, 0)])
    visited: Set[str] = {start_node}
    if include_self:
        distances[operation_id] = 0

    while queue:
        curr_node, depth = queue.popleft()
        for _, target_node, edge_data in sorted(graph.out_edges(curr_node, data=True)):
            if edge_data.get("relationship") != REL_NEXT_OPERATION:
                continue
            if target_node not in visited:
                visited.add(target_node)
                target_op_id = str(graph.nodes[target_node]["entity_id"])
                distances[target_op_id] = depth + 1
                queue.append((target_node, depth + 1))
    return distances


def get_upstream_operations(
    graph: nx.DiGraph,
    operation_id: str,
    include_self: bool = False,
) -> Dict[str, int]:
    """Return {op_id: hop_distance} that precede operation_id via REL_NEXT_OPERATION."""
    start_node = make_node_id(NODE_TYPE_OPERATION, operation_id)
    if start_node not in graph:
        return {operation_id: 0} if include_self else {}

    distances: Dict[str, int] = {}
    queue: deque = deque([(start_node, 0)])
    visited: Set[str] = {start_node}
    if include_self:
        distances[operation_id] = 0

    while queue:
        curr_node, depth = queue.popleft()
        for src_node, _, edge_data in sorted(graph.in_edges(curr_node, data=True)):
            if edge_data.get("relationship") != REL_NEXT_OPERATION:
                continue
            if src_node not in visited:
                visited.add(src_node)
                src_op_id = str(graph.nodes[src_node]["entity_id"])
                distances[src_op_id] = depth + 1
                queue.append((src_node, depth + 1))
    return distances


def get_compatible_machines_from_graph(
    graph: nx.DiGraph,
    operation_id: str,
) -> List[Dict[str, Any]]:
    """Query REL_CAN_RUN_ON edges from Manufacturing Genome ordered by compatibility score desc."""
    op_node = make_node_id(NODE_TYPE_OPERATION, operation_id)
    if op_node not in graph:
        return []
    candidates: List[Dict[str, Any]] = []
    for _, target_node, edge_data in graph.out_edges(op_node, data=True):
        if edge_data.get("relationship") != REL_CAN_RUN_ON:
            continue
        m_id = str(graph.nodes[target_node]["entity_id"])
        candidates.append(
            {
                "machine_id": m_id,
                "compatibility_score": float(edge_data.get("compatibility_score", 0.5)),
                "capability_level": int(edge_data.get("capability_level", 1)),
            }
        )
    candidates.sort(key=lambda c: (-c["compatibility_score"], -c["capability_level"], c["machine_id"]))
    return candidates


def get_order_operations_from_graph(
    graph: nx.DiGraph,
    order_id: str,
) -> List[str]:
    """Query REL_CONTAINS edges from order node sorted by sequence_number."""
    order_node = make_node_id(NODE_TYPE_ORDER, order_id)
    if order_node not in graph:
        return []
    op_items: List[Tuple[int, str]] = []
    for _, target_node, edge_data in graph.out_edges(order_node, data=True):
        if edge_data.get("relationship") != REL_CONTAINS:
            continue
        op_id = str(graph.nodes[target_node]["entity_id"])
        seq = int(graph.nodes[target_node].get("sequence_number", 0))
        op_items.append((seq, op_id))
    op_items.sort()
    return [op_id for _, op_id in op_items]
