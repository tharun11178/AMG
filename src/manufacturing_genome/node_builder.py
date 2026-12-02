"""Node creation functions for the AMG-DM Manufacturing Genome graph."""

from typing import Any, Dict, List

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


def _clean_attrs(row: Dict[str, Any]) -> Dict[str, Any]:
    """Drop None-valued optional fields so GraphML serialization stays lossless and clean."""
    return {k: v for k, v in row.items() if v is not None}


def add_all_nodes(
    graph: nx.DiGraph,
    datasets: Dict[str, List[Dict[str, Any]]],
) -> None:
    """Populate typed entity nodes from all validated master and transactional datasets."""
    entity_specs = [
        ("machines", NODE_TYPE_MACHINE, "machine_id"),
        ("products", NODE_TYPE_PRODUCT, "product_id"),
        ("orders", NODE_TYPE_ORDER, "order_id"),
        ("operations", NODE_TYPE_OPERATION, "operation_id"),
        ("processes", NODE_TYPE_PROCESS, "process_id"),
        ("materials", NODE_TYPE_MATERIAL, "material_id"),
        ("tools", NODE_TYPE_TOOL, "tool_id"),
    ]

    for table_name, node_type, id_col in entity_specs:
        for row in datasets.get(table_name, []):
            entity_id = str(row[id_col])
            node_id = make_node_id(node_type, entity_id)
            attrs = _clean_attrs(row)
            attrs["node_type"] = node_type
            attrs["entity_id"] = entity_id
            graph.add_node(node_id, **attrs)
