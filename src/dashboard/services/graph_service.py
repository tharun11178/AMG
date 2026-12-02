"""Phase 6 Manufacturing Genome exploration & focused neighborhood extraction service."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.utils.caching import cached_resource
from src.manufacturing_genome.graph_analysis import analyze_manufacturing_graph
from src.manufacturing_genome.graph_export import reload_graph_from_json
from src.manufacturing_genome.graph_schema import APPROVED_NODE_TYPES


@cached_resource(maxsize=4)
def _load_graph_cached(graph_path_str: str) -> nx.DiGraph:
    return reload_graph_from_json(Path(graph_path_str))


def get_genome_overview(config: DashboardConfig = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Load Manufacturing Genome metadata, structural statistics, and inspectable nodes."""
    if not config.graph_json_path.exists():
        return {"ok": False, "error": f"Missing Manufacturing Genome graph: {config.graph_json_path}"}
    try:
        graph = _load_graph_cached(str(config.graph_json_path))
        stats = analyze_manufacturing_graph(graph)
    except Exception as exc:
        return {"ok": False, "error": f"Failed loading graph: {exc}"}

    nodes_catalog: List[Dict[str, Any]] = []
    for nid, attrs in sorted(graph.nodes(data=True)):
        nodes_catalog.append(
            {
                "node_id": nid,
                "node_type": str(attrs.get("node_type", "Unknown")),
                "entity_id": str(attrs.get("entity_id", nid)),
                "label": str(
                    attrs.get("machine_name")
                    or attrs.get("product_name")
                    or attrs.get("process_name")
                    or attrs.get("material_name")
                    or attrs.get("tool_name")
                    or attrs.get("entity_id")
                    or nid
                ),
            }
        )
    return {
        "ok": True,
        "error": None,
        "graph": graph,
        "stats": stats,
        "node_types": sorted(APPROVED_NODE_TYPES),
        "nodes_catalog": nodes_catalog,
    }


def inspect_genome_node(
    graph: nx.DiGraph,
    node_id: str,
    relationship_filter: Optional[str] = None,
) -> Dict[str, Any]:
    """Inspect one Genome node's attributes, incoming/outgoing links, and focused neighborhood subgraph."""
    if node_id not in graph:
        return {"ok": False, "error": f"Node {node_id!r} not found in Manufacturing Genome."}

    attrs = {k: v for k, v in graph.nodes[node_id].items()}
    incoming: List[Dict[str, Any]] = []
    outgoing: List[Dict[str, Any]] = []
    neighbor_ids = {node_id}

    for u, v, data in sorted(graph.in_edges(node_id, data=True)):
        rel = str(data.get("relationship", "RELATED"))
        if relationship_filter and relationship_filter != "ALL" and rel != relationship_filter:
            continue
        incoming.append(
            {
                "source": u,
                "source_type": graph.nodes[u].get("node_type", ""),
                "relationship": rel,
                "attributes": {k: val for k, val in data.items() if k != "relationship"},
            }
        )
        neighbor_ids.add(u)

    for u, v, data in sorted(graph.out_edges(node_id, data=True)):
        rel = str(data.get("relationship", "RELATED"))
        if relationship_filter and relationship_filter != "ALL" and rel != relationship_filter:
            continue
        outgoing.append(
            {
                "target": v,
                "target_type": graph.nodes[v].get("node_type", ""),
                "relationship": rel,
                "attributes": {k: val for k, val in data.items() if k != "relationship"},
            }
        )
        neighbor_ids.add(v)

    sub_nodes = [{"node_id": n, **graph.nodes[n]} for n in sorted(neighbor_ids)]
    sub_edges = [
        {"source": u, "target": v, **d}
        for u, v, d in sorted(graph.subgraph(neighbor_ids).edges(data=True))
        if not relationship_filter or relationship_filter == "ALL" or d.get("relationship") == relationship_filter
    ]

    return {
        "ok": True,
        "error": None,
        "node_id": node_id,
        "node_type": attrs.get("node_type", "Unknown"),
        "entity_id": attrs.get("entity_id", node_id),
        "attributes": attrs,
        "incoming": incoming,
        "outgoing": outgoing,
        "subgraph_nodes": sub_nodes,
        "subgraph_edges": sub_edges,
    }


def extract_order_workflow_subgraph(
    graph: nx.DiGraph,
    order_id: str,
) -> Dict[str, Any]:
    """Extract focused precedence + machine compatibility subgraph for one customer order."""
    order_nid = f"ORDER:{order_id}"
    if order_nid not in graph:
        return {"ok": False, "error": f"Order {order_id!r} not found in graph."}

    op_nids = [
        v for _, v, d in graph.out_edges(order_nid, data=True) if d.get("relationship") == "CONTAINS"
    ]
    focus_nodes = {order_nid, *op_nids}
    for op_n in op_nids:
        for _, v, d in graph.out_edges(op_n, data=True):
            if d.get("relationship") in ("NEXT_OPERATION", "CAN_RUN_ON"):
                focus_nodes.add(v)

    sub = graph.subgraph(focus_nodes)
    return {
        "ok": True,
        "error": None,
        "order_id": order_id,
        "center_node": order_nid,
        "subgraph_nodes": [{"node_id": n, **graph.nodes[n]} for n in sorted(sub.nodes)],
        "subgraph_edges": [{"source": u, "target": v, **d} for u, v, d in sorted(sub.edges(data=True))],
    }
