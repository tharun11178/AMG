"""Tests for Manufacturing Genome validation, error detection, export, and reload."""

import copy
from pathlib import Path

from src.manufacturing_genome.graph_builder import build_graph_from_datasets
from src.manufacturing_genome.graph_export import (
    export_manufacturing_graph,
    reload_graph_from_graphml,
    reload_graph_from_json,
)
from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.manufacturing_genome.graph_schema import REL_NEXT_OPERATION
from src.manufacturing_genome.graph_validator import validate_manufacturing_graph


def test_v1_graph_passes_validation_losslessly() -> None:
    datasets = load_cleaned_datasets(Path("data/processed/v1"), Path("data/schemas"))
    graph = build_graph_from_datasets(datasets)
    report = validate_manufacturing_graph(graph, source_datasets=datasets)

    assert report.is_valid is True
    assert report.errors == []
    assert report.info["precedence_is_dag"] is True


def test_validator_detects_precedence_cycle_and_missing_compatibility() -> None:
    datasets = load_cleaned_datasets(Path("data/processed/v1"), Path("data/schemas"))
    graph = build_graph_from_datasets(datasets)

    # 1. Inject cycle into precedence subgraph
    bad_cycle = copy.deepcopy(graph)
    bad_cycle.add_edge(
        "OPERATION:O001-05",
        "OPERATION:O001-01",
        relationship=REL_NEXT_OPERATION,
        source_entity="O001-05",
        target_entity="O001-01",
    )
    rep_cycle = validate_manufacturing_graph(bad_cycle)
    assert rep_cycle.is_valid is False
    assert any("cycle" in err.lower() for err in rep_cycle.errors)

    # 2. Remove all CAN_RUN_ON edges from O001-02
    no_compat = copy.deepcopy(graph)
    no_compat.remove_edge("OPERATION:O001-02", "MACHINE:M02")
    rep_compat = validate_manufacturing_graph(no_compat)
    assert rep_compat.is_valid is False
    assert any("zero CAN_RUN_ON edges" in err for err in rep_compat.errors)


def test_validator_detects_bad_relationship_direction_and_source_mismatch() -> None:
    datasets = load_cleaned_datasets(Path("data/processed/v1"), Path("data/schemas"))
    graph = build_graph_from_datasets(datasets)

    # Wrong direction: Material -> Product with MADE_FROM
    bad_dir = copy.deepcopy(graph)
    bad_dir.add_edge(
        "MATERIAL:MAT001",
        "PRODUCT:PRD002",
        relationship="MADE_FROM",
        source_entity="MAT001",
        target_entity="PRD002",
    )
    rep_dir = validate_manufacturing_graph(bad_dir)
    assert rep_dir.is_valid is False
    assert any("wrong node types" in err for err in rep_dir.errors)

    # Source dataset loss mismatch: remove one machine node
    lost_node = copy.deepcopy(graph)
    lost_node.remove_node("MACHINE:M04")
    rep_loss = validate_manufacturing_graph(lost_node, source_datasets=datasets)
    assert rep_loss.is_valid is False
    assert any("Data loss/mismatch" in err for err in rep_loss.errors)


def test_export_and_reload_preserves_graph_structure_and_attributes(tmp_path: Path) -> None:
    datasets = load_cleaned_datasets(Path("data/processed/v1"), Path("data/schemas"))
    graph = build_graph_from_datasets(datasets)
    report = validate_manufacturing_graph(graph, source_datasets=datasets)
    from src.manufacturing_genome.graph_analysis import analyze_manufacturing_graph

    stats = analyze_manufacturing_graph(graph)
    paths = export_manufacturing_graph(graph, stats, report, output_dir=tmp_path)

    assert paths["graphml"].exists()
    assert paths["json"].exists()
    assert paths["summary"].exists()

    reloaded_json = reload_graph_from_json(paths["json"])
    assert reloaded_json.number_of_nodes() == graph.number_of_nodes()
    assert reloaded_json.number_of_edges() == graph.number_of_edges()
    assert reloaded_json.nodes["MACHINE:M01"]["hourly_cost"] == 500.0
    assert reloaded_json.edges["OPERATION:O001-03", "MACHINE:M03"]["compatibility_score"] == graph.edges["OPERATION:O001-03", "MACHINE:M03"]["compatibility_score"]

    reloaded_graphml = reload_graph_from_graphml(paths["graphml"])
    assert reloaded_graphml.number_of_nodes() == graph.number_of_nodes()
    assert reloaded_graphml.number_of_edges() == graph.number_of_edges()
    assert reloaded_graphml.nodes["MACHINE:M01"]["node_type"] == "Machine"
    assert reloaded_graphml.edges["OPERATION:O001-03", "MACHINE:M03"]["relationship"] == "CAN_RUN_ON"
