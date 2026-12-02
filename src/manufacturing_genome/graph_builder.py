"""Orchestrator for building, validating, analyzing, and exporting the Manufacturing Genome."""

import argparse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx

from src.manufacturing_genome.edge_builder import add_all_edges
from src.manufacturing_genome.graph_analysis import analyze_manufacturing_graph, format_order_route, get_order_route
from src.manufacturing_genome.graph_export import export_manufacturing_graph
from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.manufacturing_genome.graph_validator import GraphValidationReport, validate_manufacturing_graph
from src.manufacturing_genome.graph_visualization import render_static_graph_visualization
from src.manufacturing_genome.node_builder import add_all_nodes


def build_graph_from_datasets(datasets: Dict[str, List[Dict[str, Any]]]) -> nx.DiGraph:
    """Construct a directed Manufacturing Genome graph from typed dataset tables."""
    graph = nx.DiGraph(name="AMG-DM Manufacturing Genome")
    add_all_nodes(graph, datasets)
    add_all_edges(graph, datasets)
    return graph


def build_manufacturing_genome(
    processed_dir: Path = Path("data/processed/v1"),
    schema_dir: Path = Path("data/schemas"),
    artifact_dir: Path = Path("artifacts/manufacturing_graph"),
    visualize_order_id: Optional[str] = "O001",
) -> Tuple[nx.DiGraph, GraphValidationReport, Dict[str, Any], Dict[str, Path]]:
    """Run the full Phase 6 Manufacturing Genome pipeline from cleaned data to exported artifacts."""
    datasets = load_cleaned_datasets(processed_dir=processed_dir, schema_dir=schema_dir)
    graph = build_graph_from_datasets(datasets)

    validation_report = validate_manufacturing_graph(graph, source_datasets=datasets)
    if not validation_report.is_valid:
        raise ValueError(f"Manufacturing Genome failed validation: {validation_report.errors}")

    analysis_summary = analyze_manufacturing_graph(graph)
    exported_paths = export_manufacturing_graph(
        graph=graph,
        analysis_summary=analysis_summary,
        validation_report=validation_report,
        output_dir=artifact_dir,
    )

    if visualize_order_id is not None:
        viz_info = render_static_graph_visualization(
            graph=graph,
            output_path=artifact_dir / f"order_{visualize_order_id}_route.png",
            order_id=visualize_order_id,
        )
        analysis_summary["visualization"] = viz_info

    return graph, validation_report, analysis_summary, exported_paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Build AMG-DM Phase 6 Manufacturing Genome graph.")
    parser.add_argument("--version", default="v1", help="Cleaned dataset version under data/processed/.")
    parser.add_argument("--order", default="O001", help="Order ID for route traversal & visualization.")
    args = parser.parse_args()

    graph, val_rep, analysis, paths = build_manufacturing_genome(
        processed_dir=Path("data/processed") / args.version,
        visualize_order_id=args.order,
    )
    print(f"Built Manufacturing Genome: nodes={graph.number_of_nodes()}, edges={graph.number_of_edges()}")
    print(f"Validation passed={val_rep.is_valid}, warnings={len(val_rep.warnings)}")
    print(f"Exported artifacts: { {k: str(v) for k, v in paths.items()} }")
    if "visualization" in analysis:
        print(f"Visualization: {analysis['visualization']}")
    route = get_order_route(graph, args.order)
    print("\n" + format_order_route(route))


if __name__ == "__main__":
    main()
