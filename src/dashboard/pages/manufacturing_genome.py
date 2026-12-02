"""Page 02: Interactive Manufacturing Genome Knowledge Graph Explorer."""

import html
from typing import Optional

from src.dashboard.components.charts import render_focused_genome_svg
from src.dashboard.components.filters import render_filter_form, render_select
from src.dashboard.components.metric_cards import render_metric_cards
from src.dashboard.components.notifications import render_alert, render_empty_state
from src.dashboard.components.tables import render_table
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.graph_service import (
    extract_order_workflow_subgraph,
    get_genome_overview,
    inspect_genome_node,
)
from src.dashboard.utils.formatting import provenance_badge


def render_manufacturing_genome_page(
    node_type_filter: str = "ALL",
    selected_node: str = "OPERATION:O005-01",
    rel_filter: str = "ALL",
    order_focus: str = "NONE",
    config: DashboardConfig = DEFAULT_CONFIG,
) -> str:
    ov = get_genome_overview(config)
    if not ov["ok"]:
        return render_empty_state("Manufacturing Genome Unavailable", ov["error"])

    graph = ov["graph"]
    stats = ov["stats"]
    fjsp = stats.get("fjsp_flexibility", {})

    catalog = ov["nodes_catalog"]
    if node_type_filter != "ALL":
        filtered_nodes = [n for n in catalog if n["node_type"] == node_type_filter]
    else:
        filtered_nodes = catalog

    if selected_node not in graph and filtered_nodes:
        selected_node = filtered_nodes[0]["node_id"]

    node_info = inspect_genome_node(graph, selected_node, relationship_filter=rel_filter)
    order_sub = (
        extract_order_workflow_subgraph(graph, order_focus)
        if order_focus != "NONE"
        else None
    )

    cards = [
        {"label": "Total Genome Nodes", "value": stats["total_nodes"], "sub": "Machines, Products, Orders, Ops, Processes, Materials, Tools", "tone": "info", "tag": "Genome"},
        {"label": "Total Relationships", "value": stats["total_edges"], "sub": f"Mean Degree: {stats['degree_statistics']['mean_degree']}", "tone": "info", "tag": "Genome"},
        {"label": "Flexible Operations", "value": f"{fjsp.get('operations_with_multiple_compatible_machines', 0)} / {fjsp.get('total_operations', 0)}", "sub": f"Mean Compat Machines/Op: {fjsp.get('mean_compatible_machines_per_op', 0)}", "tone": "success", "tag": "FJSP"},
        {"label": "Active Focus View", "value": order_focus if order_focus != "NONE" else selected_node, "sub": "Focused ego/order layout prevents hairball overlap", "tone": "info", "tag": "Interactive"},
    ]

    type_opts = [("ALL", "All 7 Entity Types")] + [(t, t) for t in ov["node_types"]]
    node_opts = [(n["node_id"], f"{n['node_id']} — {n['label']}") for n in filtered_nodes]
    rel_opts = [("ALL", "All Relationships")] + [
        (r, r) for r in ("CONTAINS", "PRODUCES", "REQUIRES_PROCESS", "CAN_RUN_ON", "NEXT_OPERATION", "MADE_FROM", "REQUIRES_TOOL", "HAS_CAPABILITY")
    ]
    order_opts = [("NONE", "Node Ego Focus (Selected Node)"), ("O001", "Order O001 Full Route"), ("O002", "Order O002 Full Route"), ("O003", "Order O003 Full Route"), ("O004", "Order O004 Full Route"), ("O005", "Order O005 Full Route")]

    filter_html = render_filter_form(
        "/genome",
        [
            render_select("node_type", "Filter Entity Type", type_opts, node_type_filter),
            render_select("node_id", "Inspect Node", node_opts, selected_node),
            render_select("rel", "Relationship Filter", rel_opts, rel_filter),
            render_select("order_focus", "Order Route View", order_opts, order_focus),
        ],
        "Update Graph View",
    )

    if order_sub and order_sub["ok"]:
        svg_html = render_focused_genome_svg(
            order_sub["subgraph_nodes"],
            order_sub["subgraph_edges"],
            order_sub["center_node"],
            title=f"Order {order_focus} Precedence & Machine Compatibility Subgraph",
        )
    elif node_info["ok"]:
        svg_html = render_focused_genome_svg(
            node_info["subgraph_nodes"],
            node_info["subgraph_edges"],
            node_info["node_id"],
            title=f"Focused Neighborhood of {node_info['node_id']} ({node_info['node_type']})",
        )
    else:
        svg_html = render_empty_state("Node Inspection Error", node_info.get("error", "Unknown error"))

    attr_rows = [{"attribute": k, "value": v} for k, v in sorted((node_info.get("attributes") or {}).items())]
    in_rows = [{"source": r["source"], "source_type": r["source_type"], "relationship": r["relationship"], "details": str(r["attributes"])} for r in (node_info.get("incoming") or [])]
    out_rows = [{"target": r["target"], "target_type": r["target_type"], "relationship": r["relationship"], "details": str(r["attributes"])} for r in (node_info.get("outgoing") or [])]

    return f"""
{render_alert("info", "Focused Subgraph Exploration", "Rather than rendering all 66 nodes simultaneously in an unreadable layout, AMG-DM displays focused 1-hop node neighborhoods or single-order routing & machine-compatibility slices.")}
{render_metric_cards(cards)}
{filter_html}
<div class="card">
  <h2>Knowledge Graph Visualization {provenance_badge("historical", "Phase 6 Genome")}</h2>
  {svg_html}
</div>
<div class="grid-3">
  <div class="card">
    <h2>Selected Node Attributes</h2>
    <p><strong>ID:</strong> <code>{html.escape(str(node_info.get('node_id','')))}</code> | <strong>Type:</strong> {html.escape(str(node_info.get('node_type','')))}</p>
    {render_table(attr_rows, [("attribute", "Attribute"), ("value", "Value")], empty_title="No Attributes", empty_message="Node has no attributes.")}
  </div>
  <div class="card">
    <h2>Incoming Relationships ({len(in_rows)})</h2>
    {render_table(in_rows, [("source", "Source"), ("source_type", "Type"), ("relationship", "Rel"), ("details", "Edge Data")], empty_title="None", empty_message="No incoming edges match filter.")}
  </div>
  <div class="card">
    <h2>Outgoing Relationships ({len(out_rows)})</h2>
    {render_table(out_rows, [("target", "Target"), ("target_type", "Type"), ("relationship", "Rel"), ("details", "Edge Data")], empty_title="None", empty_message="No outgoing edges match filter.")}
  </div>
</div>
"""
