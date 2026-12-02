"""Graph export and reload utilities for JSON, GraphML, and summary artifacts."""

import json
from pathlib import Path
from typing import Any, Dict

import networkx as nx

from src.manufacturing_genome.graph_validator import GraphValidationReport


def _prepare_graphml_safe_copy(graph: nx.DiGraph) -> nx.DiGraph:
    """Return a copy where all attributes are GraphML-safe scalars (no None/list/dict)."""
    safe_g = nx.DiGraph()
    for node_id, attrs in graph.nodes(data=True):
        clean_attrs: Dict[str, Any] = {}
        for k, v in attrs.items():
            if v is None:
                continue
            if isinstance(v, (bool, int, float, str)):
                clean_attrs[k] = v
            else:
                clean_attrs[k] = json.dumps(v)
        safe_g.add_node(node_id, **clean_attrs)

    for u, v, attrs in graph.edges(data=True):
        clean_edge: Dict[str, Any] = {}
        for k, val in attrs.items():
            if val is None:
                continue
            if isinstance(val, (bool, int, float, str)):
                clean_edge[k] = val
            else:
                clean_edge[k] = json.dumps(val)
        safe_g.add_edge(u, v, **clean_edge)

    return safe_g


def export_manufacturing_graph(
    graph: nx.DiGraph,
    analysis_summary: Dict[str, Any],
    validation_report: GraphValidationReport,
    output_dir: Path = Path("artifacts/manufacturing_graph"),
) -> Dict[str, Path]:
    """Export Manufacturing Genome to GraphML, node-link JSON, and summary JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. GraphML (using safe scalar copy)
    graphml_path = output_dir / "graph.graphml"
    nx.write_graphml(_prepare_graphml_safe_copy(graph), graphml_path)

    # 2. Lossless node-link JSON
    json_path = output_dir / "graph.json"
    node_link_payload = nx.node_link_data(graph, edges="links")
    json_path.write_text(json.dumps(node_link_payload, indent=2), encoding="utf-8")

    # 3. Graph summary JSON
    summary_path = output_dir / "graph_summary.json"
    summary_payload = {
        "graph_type": "nx.DiGraph",
        "validation": validation_report.to_dict(),
        "analysis": analysis_summary,
    }
    summary_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    return {
        "graphml": graphml_path,
        "json": json_path,
        "summary": summary_path,
    }


def reload_graph_from_json(json_path: Path) -> nx.DiGraph:
    """Reload a Manufacturing Genome DiGraph from node-link JSON preserving attributes."""
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    return nx.node_link_graph(payload, directed=True, multigraph=False, edges="links")


def reload_graph_from_graphml(graphml_path: Path) -> nx.DiGraph:
    """Reload a Manufacturing Genome DiGraph from GraphML preserving attributes."""
    return nx.read_graphml(graphml_path)
