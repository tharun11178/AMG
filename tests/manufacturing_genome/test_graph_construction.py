"""Tests for Manufacturing Genome construction, IDs, relationships, analysis, and route traversal."""

from pathlib import Path

from src.manufacturing_genome.graph_analysis import (
    analyze_manufacturing_graph,
    format_order_route,
    get_order_route,
)
from src.manufacturing_genome.graph_builder import build_graph_from_datasets
from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.manufacturing_genome.graph_schema import (
    APPROVED_NODE_TYPES,
    APPROVED_RELATIONSHIPS,
    NODE_TYPE_MACHINE,
    NODE_TYPE_OPERATION,
    NODE_TYPE_ORDER,
    NODE_TYPE_PROCESS,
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
from src.manufacturing_genome.graph_visualization import render_static_graph_visualization


def test_build_v1_graph_counts_types_and_identifiers() -> None:
    datasets = load_cleaned_datasets(Path("data/processed/v1"), Path("data/schemas"))
    graph = build_graph_from_datasets(datasets)

    assert graph.number_of_nodes() == 60
    assert graph.number_of_edges() == 154

    node_types = {attrs["node_type"] for _, attrs in graph.nodes(data=True)}
    assert node_types == APPROVED_NODE_TYPES

    rel_types = {attrs["relationship"] for _, _, attrs in graph.edges(data=True)}
    assert rel_types == APPROVED_RELATIONSHIPS

    # Verify globally unique prefixed IDs retain original entity_id
    assert "MACHINE:M01" in graph
    assert graph.nodes["MACHINE:M01"]["entity_id"] == "M01"
    assert "PRODUCT:PRD001" in graph
    assert "ORDER:O001" in graph
    assert "OPERATION:O001-01" in graph
    assert "PROCESS:PRC001" in graph
    assert "MATERIAL:MAT001" in graph
    assert "TOOL:T001" in graph


def test_relationships_compatibility_and_precedence() -> None:
    datasets = load_cleaned_datasets(Path("data/processed/v1"), Path("data/schemas"))
    graph = build_graph_from_datasets(datasets)

    # Order -> Product & Order -> Operation
    o1 = make_node_id(NODE_TYPE_ORDER, "O001")
    assert graph.edges[o1, "PRODUCT:PRD001"]["relationship"] == REL_PRODUCES
    assert graph.edges[o1, "OPERATION:O001-01"]["relationship"] == REL_CONTAINS

    # Product -> Material & Operation -> Process/Tool
    assert graph.edges["PRODUCT:PRD001", "MATERIAL:MAT003"]["relationship"] == REL_MADE_FROM
    assert graph.edges["OPERATION:O001-01", "PROCESS:PRC001"]["relationship"] == REL_REQUIRES_PROCESS
    assert graph.edges["OPERATION:O001-01", "TOOL:T001"]["relationship"] == REL_REQUIRES_TOOL

    # Precedence chain for O001
    assert graph.edges["OPERATION:O001-01", "OPERATION:O001-02"]["relationship"] == REL_NEXT_OPERATION
    assert graph.edges["OPERATION:O001-04", "OPERATION:O001-05"]["relationship"] == REL_NEXT_OPERATION

    # FJSP compatibility: Drilling O001-03 can run on M01 and M03 (only compatible=True edges added)
    op_drill = make_node_id(NODE_TYPE_OPERATION, "O001-03")
    can_run_targets = {
        v for _, v, d in graph.out_edges(op_drill, data=True) if d["relationship"] == REL_CAN_RUN_ON
    }
    assert can_run_targets == {"MACHINE:M01", "MACHINE:M03"}
    assert graph.edges[op_drill, "MACHINE:M03"]["compatible"] is True
    assert 0.0 < graph.edges[op_drill, "MACHINE:M03"]["compatibility_score"] <= 1.0

    # Machine capability: M01 -> PRC003, PRC004 (plus provisional PRC001, PRC006)
    m1_caps = {
        v for _, v, d in graph.out_edges("MACHINE:M01", data=True) if d["relationship"] == REL_HAS_CAPABILITY
    }
    assert "PROCESS:PRC003" in m1_caps
    assert "PROCESS:PRC004" in m1_caps


def test_graph_analysis_and_route_traversal() -> None:
    datasets = load_cleaned_datasets(Path("data/processed/v1"), Path("data/schemas"))
    graph = build_graph_from_datasets(datasets)

    stats = analyze_manufacturing_graph(graph)
    assert stats["total_nodes"] == 60
    assert stats["total_edges"] == 154
    assert stats["fjsp_flexibility"]["total_operations"] == 25
    assert stats["fjsp_flexibility"]["operations_with_multiple_compatible_machines"] == 15
    assert stats["precedence_statistics"]["is_dag"] is True
    assert stats["precedence_statistics"]["longest_chain_ops"] == 6

    route_o1 = get_order_route(graph, "O001")
    assert route_o1["process_sequence"] == ["Cutting", "Turning", "Drilling", "Grinding", "Inspection"]
    formatted = format_order_route(route_o1)
    assert "Order O001 (Shaft x20, Material: Carbon Steel)" in formatted
    assert "M03" in formatted


def test_optional_static_visualization(tmp_path: Path) -> None:
    datasets = load_cleaned_datasets(Path("data/processed/v1"), Path("data/schemas"))
    graph = build_graph_from_datasets(datasets)

    out_png = tmp_path / "order_O003.png"
    viz_res = render_static_graph_visualization(graph, output_path=out_png, order_id="O003")
    assert viz_res["rendered"] is True
    assert Path(viz_res["path"]).exists()

    out_filtered = tmp_path / "machines_processes.png"
    viz_mp = render_static_graph_visualization(
        graph,
        output_path=out_filtered,
        allowed_node_types={NODE_TYPE_MACHINE, NODE_TYPE_PROCESS},
    )
    assert viz_mp["nodes"] == 10
    assert viz_mp["edges"] == 9
