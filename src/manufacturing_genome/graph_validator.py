"""Graph schema and structural validator for the AMG-DM Manufacturing Genome."""

from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

import networkx as nx

from src.manufacturing_genome.graph_schema import (
    APPROVED_NODE_TYPES,
    APPROVED_RELATIONSHIPS,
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
    RELATIONSHIP_SIGNATURES,
    REQUIRED_NODE_ATTRIBUTES,
)


@dataclass
class GraphValidationReport:
    """Validation report distinguishing errors, warnings, and informational statistics."""

    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def validate_manufacturing_graph(
    graph: nx.DiGraph,
    source_datasets: Optional[Dict[str, List[Dict[str, Any]]]] = None,
) -> GraphValidationReport:
    """Validate graph schema, connectivity, DAG precedence, compatibility, and completeness."""
    errors: List[str] = []
    warnings: List[str] = []

    node_type_counts: Counter = Counter()
    seen_entity_keys: set = set()

    # 1. Node checks: node_type, unique (node_type, entity_id), required attributes
    for node_id, attrs in graph.nodes(data=True):
        ntype = attrs.get("node_type")
        if ntype not in APPROVED_NODE_TYPES:
            errors.append(f"Node {node_id!r} has invalid or missing node_type: {ntype!r}.")
            continue
        node_type_counts[ntype] += 1

        entity_id = attrs.get("entity_id")
        if entity_id is None:
            errors.append(f"Node {node_id!r} is missing 'entity_id'.")
        else:
            ekey = (ntype, str(entity_id))
            if ekey in seen_entity_keys:
                errors.append(f"Duplicate entity key {ekey} detected.")
            seen_entity_keys.add(ekey)

        for req_attr in REQUIRED_NODE_ATTRIBUTES.get(ntype, ()):
            if req_attr not in attrs or attrs[req_attr] is None:
                errors.append(f"Node {node_id!r} ({ntype}) missing required attribute '{req_attr}'.")

    # Verify all required node types are present
    for expected_type in APPROVED_NODE_TYPES:
        if node_type_counts.get(expected_type, 0) == 0:
            errors.append(f"Required node_type '{expected_type}' has 0 nodes in graph.")

    # 2. Edge checks: approved relationship, endpoint existence, directional signature
    rel_counts: Counter = Counter()
    out_edges_by_rel: Dict[str, Dict[str, List[str]]] = {rel: {} for rel in APPROVED_RELATIONSHIPS}

    for u, v, attrs in graph.edges(data=True):
        rel = attrs.get("relationship")
        if rel not in APPROVED_RELATIONSHIPS:
            errors.append(f"Edge ({u!r} -> {v!r}) has unapproved relationship {rel!r}.")
            continue
        rel_counts[rel] += 1

        if u not in graph or v not in graph:
            errors.append(f"Edge ({u!r} -> {v!r}) references missing node.")
            continue

        u_type = graph.nodes[u].get("node_type")
        v_type = graph.nodes[v].get("node_type")
        expected_u, expected_v = RELATIONSHIP_SIGNATURES[rel]
        if (u_type, v_type) != (expected_u, expected_v):
            errors.append(
                f"Edge ({u!r} -> {v!r}) has relationship '{rel}' with wrong node types ({u_type} -> {v_type}); expected ({expected_u} -> {expected_v})."
            )

        out_edges_by_rel[rel].setdefault(u, []).append(v)

        if rel == REL_CAN_RUN_ON:
            if attrs.get("compatible") is not True:
                errors.append(f"CAN_RUN_ON edge ({u} -> {v}) has compatible != True.")
            score = attrs.get("compatibility_score")
            if score is None or not (0.0 < float(score) <= 1.0):
                errors.append(f"CAN_RUN_ON edge ({u} -> {v}) has invalid compatibility_score: {score!r}.")

    # 3. Structural entity relationship completeness
    order_nodes = [n for n, d in graph.nodes(data=True) if d.get("node_type") == NODE_TYPE_ORDER]
    op_nodes = [n for n, d in graph.nodes(data=True) if d.get("node_type") == NODE_TYPE_OPERATION]
    prod_nodes = [n for n, d in graph.nodes(data=True) if d.get("node_type") == NODE_TYPE_PRODUCT]
    mach_nodes = [n for n, d in graph.nodes(data=True) if d.get("node_type") == NODE_TYPE_MACHINE]

    for o_node in order_nodes:
        if not out_edges_by_rel[REL_CONTAINS].get(o_node):
            errors.append(f"Order {o_node} has no CONTAINS edges to operations.")
        if len(out_edges_by_rel[REL_PRODUCES].get(o_node, [])) != 1:
            errors.append(f"Order {o_node} must have exactly 1 PRODUCES edge to a Product.")

    for p_node in prod_nodes:
        if len(out_edges_by_rel[REL_MADE_FROM].get(p_node, [])) != 1:
            errors.append(f"Product {p_node} must have exactly 1 MADE_FROM edge to a Material.")

    in_contains = {v for targets in out_edges_by_rel[REL_CONTAINS].values() for v in targets}
    for op_node in op_nodes:
        if op_node not in in_contains:
            errors.append(f"Operation {op_node} is not linked from any Order via CONTAINS.")
        if len(out_edges_by_rel[REL_REQUIRES_PROCESS].get(op_node, [])) != 1:
            errors.append(f"Operation {op_node} must have exactly 1 REQUIRES_PROCESS edge.")
        if not out_edges_by_rel[REL_CAN_RUN_ON].get(op_node):
            errors.append(f"Operation {op_node} has zero CAN_RUN_ON edges (no compatible machine).")
        if not out_edges_by_rel[REL_REQUIRES_TOOL].get(op_node):
            warnings.append(f"Operation {op_node} has no REQUIRES_TOOL edge.")

    for m_node in mach_nodes:
        if not out_edges_by_rel[REL_HAS_CAPABILITY].get(m_node):
            warnings.append(f"Machine {m_node} has zero HAS_CAPABILITY edges.")

    # 4. Precedence subgraph DAG acyclicity & same-order check
    prec_edges = [
        (u, v) for u, v, d in graph.edges(data=True) if d.get("relationship") == REL_NEXT_OPERATION
    ]
    prec_subgraph = nx.DiGraph()
    prec_subgraph.add_nodes_from(op_nodes)
    prec_subgraph.add_edges_from(prec_edges)
    if not nx.is_directed_acyclic_graph(prec_subgraph):
        cycles = list(nx.simple_cycles(prec_subgraph))
        errors.append(f"Operation precedence subgraph contains cycle(s): {cycles[:5]}")

    for u, v in prec_edges:
        if graph.nodes[u].get("order_id") != graph.nodes[v].get("order_id"):
            errors.append(f"NEXT_OPERATION edge ({u} -> {v}) crosses different orders.")

    # 5. Source data lossless check (optional datasets comparison)
    if source_datasets is not None:
        table_to_type = {
            "machines": NODE_TYPE_MACHINE,
            "products": NODE_TYPE_PRODUCT,
            "orders": NODE_TYPE_ORDER,
            "operations": NODE_TYPE_OPERATION,
            "processes": NODE_TYPE_PROCESS,
            "materials": NODE_TYPE_MATERIAL,
            "tools": NODE_TYPE_TOOL,
        }
        for table, ntype in table_to_type.items():
            expected_n = len(source_datasets.get(table, []))
            actual_n = node_type_counts.get(ntype, 0)
            if expected_n != actual_n:
                errors.append(
                    f"Data loss/mismatch for {table} ({ntype}): source has {expected_n} rows, graph has {actual_n} nodes."
                )

        expected_compat = sum(
            1 for r in source_datasets.get("operation_machine_compatibility", []) if r.get("compatible") is True
        )
        if expected_compat != rel_counts.get(REL_CAN_RUN_ON, 0):
            errors.append(
                f"CAN_RUN_ON count mismatch: source compatible rows={expected_compat}, graph edges={rel_counts.get(REL_CAN_RUN_ON, 0)}."
            )

        expected_prec = len(source_datasets.get("operation_precedence", []))
        if expected_prec != rel_counts.get(REL_NEXT_OPERATION, 0):
            errors.append(
                f"NEXT_OPERATION count mismatch: source rows={expected_prec}, graph edges={rel_counts.get(REL_NEXT_OPERATION, 0)}."
            )

    info = {
        "total_nodes": graph.number_of_nodes(),
        "total_edges": graph.number_of_edges(),
        "nodes_by_type": dict(node_type_counts),
        "edges_by_relationship": dict(rel_counts),
        "precedence_is_dag": nx.is_directed_acyclic_graph(prec_subgraph),
    }

    return GraphValidationReport(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        info=info,
    )
