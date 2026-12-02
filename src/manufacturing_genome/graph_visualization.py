"""Optional static Manufacturing Genome visualization (order-focused and entity-filtered)."""

from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx

from src.manufacturing_genome.graph_schema import (
    NODE_TYPE_MACHINE,
    NODE_TYPE_MATERIAL,
    NODE_TYPE_OPERATION,
    NODE_TYPE_ORDER,
    NODE_TYPE_PROCESS,
    NODE_TYPE_PRODUCT,
    NODE_TYPE_TOOL,
    make_node_id,
)

NODE_COLORS: Dict[str, str] = {
    NODE_TYPE_ORDER: "#2563eb",
    NODE_TYPE_PRODUCT: "#7c3aed",
    NODE_TYPE_MATERIAL: "#059669",
    NODE_TYPE_OPERATION: "#d97706",
    NODE_TYPE_PROCESS: "#0891b2",
    NODE_TYPE_MACHINE: "#dc2626",
    NODE_TYPE_TOOL: "#4b5563",
}


def filter_order_subgraph(graph: nx.DiGraph, order_id: str) -> nx.DiGraph:
    """Extract a focused subgraph containing one order, its product, material, ops, processes, tools, and machines."""
    order_node = make_node_id(NODE_TYPE_ORDER, order_id)
    if order_node not in graph:
        raise KeyError(f"Order {order_id!r} not found in graph.")

    selected: Set[str] = {order_node}
    for _, target in graph.out_edges(order_node):
        selected.add(target)
        # Expand 1 hop from Product (Material) and from Operations (Process, Machine, Tool)
        for _, nested in graph.out_edges(target):
            selected.add(nested)

    return graph.subgraph(selected).copy()


def render_static_graph_visualization(
    graph: nx.DiGraph,
    output_path: Path,
    order_id: Optional[str] = None,
    allowed_node_types: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """Render a focused static visualization via Matplotlib PNG (with SVG fallback if DLL blocked)."""
    sub = filter_order_subgraph(graph, order_id) if order_id else graph
    if allowed_node_types:
        keep = [n for n, d in sub.nodes(data=True) if d.get("node_type") in allowed_node_types]
        sub = sub.subgraph(keep).copy()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    title = f"AMG-DM Manufacturing Genome — Order {order_id}" if order_id else "AMG-DM Manufacturing Genome"

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(13, 8))
        pos = nx.spring_layout(sub, seed=42, k=1.4)

        for ntype, color in NODE_COLORS.items():
            nodelist = [n for n, d in sub.nodes(data=True) if d.get("node_type") == ntype]
            if nodelist:
                nx.draw_networkx_nodes(sub, pos, nodelist=nodelist, node_color=color, node_size=900, alpha=0.92, label=ntype, ax=ax)

        nx.draw_networkx_edges(sub, pos, arrows=True, arrowstyle="-|>", arrowsize=14, edge_color="#64748b", alpha=0.75, ax=ax)
        labels = {n: str(d.get("entity_id", n)) for n, d in sub.nodes(data=True)}
        nx.draw_networkx_labels(sub, pos, labels=labels, font_size=8, font_color="white", font_weight="bold", ax=ax)
        edge_labels = {(u, v): str(d.get("relationship", "")) for u, v, d in sub.edges(data=True)}
        nx.draw_networkx_edge_labels(sub, pos, edge_labels=edge_labels, font_size=6, font_color="#1e293b", ax=ax)

        ax.set_title(title, fontsize=12, fontweight="bold")
        ax.legend(loc="upper left", fontsize=8, frameon=True)
        ax.axis("off")
        fig.tight_layout()
        fig.savefig(output_path, dpi=150)
        plt.close(fig)
        return {"rendered": True, "backend": "matplotlib", "path": str(output_path), "nodes": sub.number_of_nodes(), "edges": sub.number_of_edges()}
    except Exception as exc:
        # Pure-Python layered SVG fallback so restricted sandboxes still get a clean static graphic
        svg_path = output_path.with_suffix(".svg")
        svg_text = _render_layered_svg(sub, title)
        svg_path.write_text(svg_text, encoding="utf-8")
        return {
            "rendered": True,
            "backend": "svg_fallback",
            "fallback_reason": str(exc),
            "path": str(svg_path),
            "nodes": sub.number_of_nodes(),
            "edges": sub.number_of_edges(),
        }


def _render_layered_svg(graph: nx.DiGraph, title: str) -> str:
    """Render a clean pure-Python layered SVG diagram grouped by entity type."""
    layer_order = [
        NODE_TYPE_ORDER,
        NODE_TYPE_PRODUCT,
        NODE_TYPE_MATERIAL,
        NODE_TYPE_OPERATION,
        NODE_TYPE_PROCESS,
        NODE_TYPE_TOOL,
        NODE_TYPE_MACHINE,
    ]
    coords: Dict[str, Tuple[float, float]] = {}
    width = 1100
    height = 720
    col_step = width / (len(layer_order) + 1)

    for col_idx, ntype in enumerate(layer_order, start=1):
        nodes = sorted([n for n, d in graph.nodes(data=True) if d.get("node_type") == ntype])
        row_step = (height - 110) / (len(nodes) + 1)
        for row_idx, n in enumerate(nodes, start=1):
            coords[n] = (col_idx * col_step, 70 + row_idx * row_step)

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f8fafc"/>',
        f'<text x="{width / 2}" y="32" text-anchor="middle" font-family="Arial, sans-serif" font-size="18" font-weight="bold" fill="#0f172a">{escape(title)}</text>',
        '<defs><marker id="arrow" markerWidth="8" markerHeight="6" refX="18" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#64748b"/></marker></defs>',
    ]

    for u, v, d in graph.edges(data=True):
        if u not in coords or v not in coords:
            continue
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        rel = escape(str(d.get("relationship", "")))
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        svg_parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#94a3b8" stroke-width="1.3" marker-end="url(#arrow)"/>')
        svg_parts.append(f'<text x="{mx:.1f}" y="{my - 3:.1f}" text-anchor="middle" font-family="Arial, sans-serif" font-size="8" fill="#475569">{rel}</text>')

    for n, (cx, cy) in coords.items():
        attrs = graph.nodes[n]
        ntype = str(attrs.get("node_type", ""))
        color = NODE_COLORS.get(ntype, "#334155")
        label = escape(str(attrs.get("entity_id", n)))
        svg_parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="20" fill="{color}" stroke="#ffffff" stroke-width="2"/>')
        svg_parts.append(f'<text x="{cx:.1f}" y="{cy + 4:.1f}" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" font-weight="bold" fill="#ffffff">{label}</text>')

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)
