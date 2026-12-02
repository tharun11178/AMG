"""Typed relationship edge builder for the AMG-DM Manufacturing Genome graph."""

from typing import Any, Dict, List

import networkx as nx

from src.data_generation.compatibility import PROCESS_MACHINE_CAPABILITIES
from src.manufacturing_genome.graph_schema import (
    NODE_TYPE_MACHINE,
    NODE_TYPE_MATERIAL,
    NODE_TYPE_OPERATION,
    NODE_TYPE_ORDER,
    NODE_TYPE_PROCESS,
    NODE_TYPE_PRODUCT,
    NODE_TYPE_TOOL,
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


def add_all_edges(
    graph: nx.DiGraph,
    datasets: Dict[str, List[Dict[str, Any]]],
) -> None:
    """Create all typed manufacturing relationships strictly from validated datasets."""
    # 1. Order -> Product (PRODUCES)
    for order in datasets.get("orders", []):
        oid = str(order["order_id"])
        pid = str(order["product_id"])
        graph.add_edge(
            make_node_id(NODE_TYPE_ORDER, oid),
            make_node_id(NODE_TYPE_PRODUCT, pid),
            relationship=REL_PRODUCES,
            source_entity=oid,
            target_entity=pid,
        )

    # 2. Product -> Material (MADE_FROM)
    for prod in datasets.get("products", []):
        pid = str(prod["product_id"])
        mid = str(prod["material_id"])
        graph.add_edge(
            make_node_id(NODE_TYPE_PRODUCT, pid),
            make_node_id(NODE_TYPE_MATERIAL, mid),
            relationship=REL_MADE_FROM,
            source_entity=pid,
            target_entity=mid,
        )

    # 3. Order -> Operation (CONTAINS), Operation -> Process (REQUIRES_PROCESS), Operation -> Tool (REQUIRES_TOOL)
    for op in datasets.get("operations", []):
        op_id = str(op["operation_id"])
        oid = str(op["order_id"])
        prc_id = str(op["process_id"])
        op_node = make_node_id(NODE_TYPE_OPERATION, op_id)

        graph.add_edge(
            make_node_id(NODE_TYPE_ORDER, oid),
            op_node,
            relationship=REL_CONTAINS,
            source_entity=oid,
            target_entity=op_id,
        )
        graph.add_edge(
            op_node,
            make_node_id(NODE_TYPE_PROCESS, prc_id),
            relationship=REL_REQUIRES_PROCESS,
            source_entity=op_id,
            target_entity=prc_id,
        )
        tool_id = op.get("required_tool_id")
        if tool_id is not None:
            tid = str(tool_id)
            graph.add_edge(
                op_node,
                make_node_id(NODE_TYPE_TOOL, tid),
                relationship=REL_REQUIRES_TOOL,
                source_entity=op_id,
                target_entity=tid,
            )

    # 4. Operation -> Operation (NEXT_OPERATION) from operation_precedence
    for edge in datasets.get("operation_precedence", []):
        pred = str(edge["predecessor_operation_id"])
        succ = str(edge["successor_operation_id"])
        graph.add_edge(
            make_node_id(NODE_TYPE_OPERATION, pred),
            make_node_id(NODE_TYPE_OPERATION, succ),
            relationship=REL_NEXT_OPERATION,
            source_entity=pred,
            target_entity=succ,
        )

    # 5. Operation -> Machine (CAN_RUN_ON) from operation_machine_compatibility (compatible == True)
    for comp in datasets.get("operation_machine_compatibility", []):
        if comp.get("compatible") is not True:
            continue
        op_id = str(comp["operation_id"])
        m_id = str(comp["machine_id"])
        edge_attrs: Dict[str, Any] = {
            "relationship": REL_CAN_RUN_ON,
            "source_entity": op_id,
            "target_entity": m_id,
            "compatible": bool(comp["compatible"]),
            "compatibility_score": float(comp["compatibility_score"]),
        }
        if comp.get("capability_level") is not None:
            edge_attrs["capability_level"] = int(comp["capability_level"])
        graph.add_edge(
            make_node_id(NODE_TYPE_OPERATION, op_id),
            make_node_id(NODE_TYPE_MACHINE, m_id),
            **edge_attrs,
        )

    # 6. Machine -> Process (HAS_CAPABILITY) derived from machine_type + capability matrix
    process_ids = {str(p["process_id"]) for p in datasets.get("processes", [])}
    for machine in datasets.get("machines", []):
        m_id = str(machine["machine_id"])
        m_type = str(machine["machine_type"])
        for (proc_id, cap_mtype), (cap_level, _) in PROCESS_MACHINE_CAPABILITIES.items():
            if cap_mtype == m_type and proc_id in process_ids:
                graph.add_edge(
                    make_node_id(NODE_TYPE_MACHINE, m_id),
                    make_node_id(NODE_TYPE_PROCESS, proc_id),
                    relationship=REL_HAS_CAPABILITY,
                    source_entity=m_id,
                    target_entity=proc_id,
                    capability_level=int(cap_level),
                )
