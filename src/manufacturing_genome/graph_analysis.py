"""Graph statistics analysis and manufacturing route traversal for the Manufacturing Genome."""

from collections import Counter
import statistics
from typing import Any, Dict, List

import networkx as nx

from src.manufacturing_genome.graph_schema import (
    NODE_TYPE_MACHINE,
    NODE_TYPE_OPERATION,
    NODE_TYPE_ORDER,
    REL_CAN_RUN_ON,
    REL_CONTAINS,
    REL_HAS_CAPABILITY,
    REL_MADE_FROM,
    REL_NEXT_OPERATION,
    REL_PRODUCES,
    REL_REQUIRES_PROCESS,
    REL_REQUIRES_TOOL,
    make_node_id,
)


def analyze_manufacturing_graph(graph: nx.DiGraph) -> Dict[str, Any]:
    """Compute comprehensive structural, FJSP flexibility, and precedence statistics."""
    nodes_by_type: Counter = Counter(d.get("node_type") for _, d in graph.nodes(data=True))
    edges_by_rel: Counter = Counter(d.get("relationship") for _, _, d in graph.edges(data=True))

    degrees = [deg for _, deg in graph.degree()]
    in_degrees = [deg for _, deg in graph.in_degree()]
    out_degrees = [deg for _, deg in graph.out_degree()]

    op_nodes = [n for n, d in graph.nodes(data=True) if d.get("node_type") == NODE_TYPE_OPERATION]
    machine_nodes = [n for n, d in graph.nodes(data=True) if d.get("node_type") == NODE_TYPE_MACHINE]
    order_nodes = [n for n, d in graph.nodes(data=True) if d.get("node_type") == NODE_TYPE_ORDER]

    # Operations with multiple compatible machines (FJSP flexibility)
    flexible_ops: List[Dict[str, Any]] = []
    compat_counts: List[int] = []
    for op_node in op_nodes:
        compat_targets = [
            v for _, v, d in graph.out_edges(op_node, data=True) if d.get("relationship") == REL_CAN_RUN_ON
        ]
        compat_counts.append(len(compat_targets))
        if len(compat_targets) > 1:
            flexible_ops.append(
                {
                    "operation_id": graph.nodes[op_node]["entity_id"],
                    "process_id": graph.nodes[op_node].get("process_id"),
                    "compatible_machines": sorted(graph.nodes[m]["entity_id"] for m in compat_targets),
                }
            )

    # Machine capability counts
    machine_capabilities: Dict[str, List[str]] = {}
    for m_node in sorted(machine_nodes):
        m_id = str(graph.nodes[m_node]["entity_id"])
        procs = sorted(
            str(graph.nodes[v].get("process_name", graph.nodes[v]["entity_id"]))
            for _, v, d in graph.out_edges(m_node, data=True)
            if d.get("relationship") == REL_HAS_CAPABILITY
        )
        machine_capabilities[m_id] = procs

    # Precedence DAG & route length statistics per order
    prec_edges = [(u, v) for u, v, d in graph.edges(data=True) if d.get("relationship") == REL_NEXT_OPERATION]
    prec_subgraph = nx.DiGraph()
    prec_subgraph.add_nodes_from(op_nodes)
    prec_subgraph.add_edges_from(prec_edges)

    route_lengths: List[int] = []
    for o_node in order_nodes:
        ops_for_order = [
            v for _, v, d in graph.out_edges(o_node, data=True) if d.get("relationship") == REL_CONTAINS
        ]
        route_lengths.append(len(ops_for_order))

    undirected = graph.to_undirected()
    connected_components = nx.number_connected_components(undirected) if graph.number_of_nodes() > 0 else 0

    return {
        "total_nodes": graph.number_of_nodes(),
        "total_edges": graph.number_of_edges(),
        "nodes_by_entity_type": dict(nodes_by_type),
        "edges_by_relationship_type": dict(edges_by_rel),
        "degree_statistics": {
            "min_degree": min(degrees) if degrees else 0,
            "max_degree": max(degrees) if degrees else 0,
            "mean_degree": round(statistics.mean(degrees), 3) if degrees else 0.0,
            "mean_in_degree": round(statistics.mean(in_degrees), 3) if in_degrees else 0.0,
            "mean_out_degree": round(statistics.mean(out_degrees), 3) if out_degrees else 0.0,
        },
        "fjsp_flexibility": {
            "total_operations": len(op_nodes),
            "operations_with_multiple_compatible_machines": len(flexible_ops),
            "flexibility_ratio": round(len(flexible_ops) / max(1, len(op_nodes)), 3),
            "mean_compatible_machines_per_op": round(statistics.mean(compat_counts), 3) if compat_counts else 0.0,
            "flexible_operations_sample": flexible_ops[:10],
        },
        "machine_capability_counts": {
            m_id: {"count": len(procs), "processes": procs} for m_id, procs in machine_capabilities.items()
        },
        "route_statistics": {
            "total_orders": len(order_nodes),
            "min_ops_per_order": min(route_lengths) if route_lengths else 0,
            "max_ops_per_order": max(route_lengths) if route_lengths else 0,
            "mean_ops_per_order": round(statistics.mean(route_lengths), 2) if route_lengths else 0.0,
        },
        "precedence_statistics": {
            "precedence_edge_count": len(prec_edges),
            "is_dag": nx.is_directed_acyclic_graph(prec_subgraph),
            "longest_chain_ops": nx.dag_longest_path_length(prec_subgraph) + 1 if op_nodes and nx.is_directed_acyclic_graph(prec_subgraph) else 0,
        },
        "connectivity": {
            "weakly_connected_components": nx.number_weakly_connected_components(graph) if graph.number_of_nodes() > 0 else 0,
            "undirected_connected_components": connected_components,
        },
    }


def get_order_route(graph: nx.DiGraph, order_id: str) -> Dict[str, Any]:
    """Traverse the Manufacturing Genome to retrieve the complete manufacturing route for an order."""
    order_node = make_node_id(NODE_TYPE_ORDER, order_id)
    if order_node not in graph:
        raise KeyError(f"Order node {order_node!r} not found in Manufacturing Genome.")

    order_attrs = dict(graph.nodes[order_node])

    # Product & Material
    prod_nodes = [v for _, v, d in graph.out_edges(order_node, data=True) if d.get("relationship") == REL_PRODUCES]
    product_info: Dict[str, Any] = {}
    material_info: Dict[str, Any] = {}
    if prod_nodes:
        p_node = prod_nodes[0]
        product_info = dict(graph.nodes[p_node])
        mat_nodes = [v for _, v, d in graph.out_edges(p_node, data=True) if d.get("relationship") == REL_MADE_FROM]
        if mat_nodes:
            material_info = dict(graph.nodes[mat_nodes[0]])

    # Operations belonging to this order
    op_nodes = [v for _, v, d in graph.out_edges(order_node, data=True) if d.get("relationship") == REL_CONTAINS]
    prec_sub = graph.subgraph(op_nodes).edge_subgraph(
        [(u, v) for u, v, d in graph.subgraph(op_nodes).edges(data=True) if d.get("relationship") == REL_NEXT_OPERATION]
    )

    if len(op_nodes) > 0 and prec_sub.number_of_edges() > 0:
        # Topological sort broken by sequence_number for deterministic readable order
        ordered_op_nodes = list(
            nx.lexicographical_topological_sort(
                prec_sub.copy() if prec_sub.number_of_nodes() == len(op_nodes) else _ensure_nodes(prec_sub, op_nodes),
                key=lambda n: int(graph.nodes[n].get("sequence_number", 0)),
            )
        )
    else:
        ordered_op_nodes = sorted(op_nodes, key=lambda n: int(graph.nodes[n].get("sequence_number", 0)))

    steps: List[Dict[str, Any]] = []
    for op_node in ordered_op_nodes:
        op_attrs = graph.nodes[op_node]
        proc_nodes = [v for _, v, d in graph.out_edges(op_node, data=True) if d.get("relationship") == REL_REQUIRES_PROCESS]
        proc_name = graph.nodes[proc_nodes[0]].get("process_name") if proc_nodes else op_attrs.get("process_id")

        tool_nodes = [v for _, v, d in graph.out_edges(op_node, data=True) if d.get("relationship") == REL_REQUIRES_TOOL]
        tool_info = (
            {
                "tool_id": graph.nodes[tool_nodes[0]].get("entity_id"),
                "tool_name": graph.nodes[tool_nodes[0]].get("tool_name"),
            }
            if tool_nodes
            else None
        )

        compat_machines = []
        for _, m_node, edge_d in graph.out_edges(op_node, data=True):
            if edge_d.get("relationship") == REL_CAN_RUN_ON:
                compat_machines.append(
                    {
                        "machine_id": graph.nodes[m_node].get("entity_id"),
                        "machine_name": graph.nodes[m_node].get("machine_name"),
                        "compatibility_score": edge_d.get("compatibility_score"),
                        "capability_level": edge_d.get("capability_level"),
                    }
                )
        compat_machines.sort(key=lambda m: (-float(m["compatibility_score"]), str(m["machine_id"])))

        next_ops = [
            graph.nodes[v].get("entity_id")
            for _, v, d in graph.out_edges(op_node, data=True)
            if d.get("relationship") == REL_NEXT_OPERATION
        ]

        steps.append(
            {
                "operation_id": op_attrs.get("entity_id"),
                "sequence_number": op_attrs.get("sequence_number"),
                "process_id": op_attrs.get("process_id"),
                "process_name": proc_name,
                "required_tool": tool_info,
                "compatible_machines": compat_machines,
                "next_operations": sorted(str(x) for x in next_ops),
            }
        )

    return {
        "order_id": order_id,
        "quantity": order_attrs.get("quantity"),
        "product": product_info.get("product_name"),
        "material": material_info.get("material_name"),
        "process_sequence": [step["process_name"] for step in steps],
        "steps": steps,
    }


def _ensure_nodes(subgraph: nx.DiGraph, all_nodes: List[str]) -> nx.DiGraph:
    copy_g = nx.DiGraph()
    copy_g.add_nodes_from(all_nodes)
    copy_g.add_edges_from(subgraph.edges(data=True))
    return copy_g


def format_order_route(route: Dict[str, Any]) -> str:
    """Return a clean human-readable multi-line summary of an order's manufacturing route."""
    header = (
        f"Order {route['order_id']} ({route['product']} x{route['quantity']}, Material: {route['material']}): "
        + " -> ".join(str(p) for p in route["process_sequence"])
    )
    lines = [header]
    for step in route["steps"]:
        machines_str = ", ".join(
            f"{m['machine_id']} ({m['machine_name']}, score={m['compatibility_score']})"
            for m in step["compatible_machines"]
        )
        tool_str = step["required_tool"]["tool_id"] if step["required_tool"] else "None"
        lines.append(
            f"  [{step['sequence_number']}] {step['operation_id']} | {step['process_name']} | Tool: {tool_str} | Compatible: {machines_str}"
        )
    return "\n".join(lines)
