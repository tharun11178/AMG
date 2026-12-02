"""Canonical schema constants, node ID formatting, and relationship rules for the Manufacturing Genome."""

from typing import Dict, Set, Tuple

NODE_TYPE_MACHINE = "Machine"
NODE_TYPE_PRODUCT = "Product"
NODE_TYPE_ORDER = "Order"
NODE_TYPE_OPERATION = "Operation"
NODE_TYPE_PROCESS = "Process"
NODE_TYPE_MATERIAL = "Material"
NODE_TYPE_TOOL = "Tool"

APPROVED_NODE_TYPES: Set[str] = {
    NODE_TYPE_MACHINE,
    NODE_TYPE_PRODUCT,
    NODE_TYPE_ORDER,
    NODE_TYPE_OPERATION,
    NODE_TYPE_PROCESS,
    NODE_TYPE_MATERIAL,
    NODE_TYPE_TOOL,
}

NODE_ID_PREFIXES: Dict[str, str] = {
    NODE_TYPE_MACHINE: "MACHINE",
    NODE_TYPE_PRODUCT: "PRODUCT",
    NODE_TYPE_ORDER: "ORDER",
    NODE_TYPE_OPERATION: "OPERATION",
    NODE_TYPE_PROCESS: "PROCESS",
    NODE_TYPE_MATERIAL: "MATERIAL",
    NODE_TYPE_TOOL: "TOOL",
}

REL_CONTAINS = "CONTAINS"
REL_PRODUCES = "PRODUCES"
REL_REQUIRES_PROCESS = "REQUIRES_PROCESS"
REL_CAN_RUN_ON = "CAN_RUN_ON"
REL_NEXT_OPERATION = "NEXT_OPERATION"
REL_MADE_FROM = "MADE_FROM"
REL_REQUIRES_TOOL = "REQUIRES_TOOL"
REL_HAS_CAPABILITY = "HAS_CAPABILITY"

APPROVED_RELATIONSHIPS: Set[str] = {
    REL_CONTAINS,
    REL_PRODUCES,
    REL_REQUIRES_PROCESS,
    REL_CAN_RUN_ON,
    REL_NEXT_OPERATION,
    REL_MADE_FROM,
    REL_REQUIRES_TOOL,
    REL_HAS_CAPABILITY,
}

# Strict directed schema: relationship -> (expected source node_type, expected target node_type)
RELATIONSHIP_SIGNATURES: Dict[str, Tuple[str, str]] = {
    REL_CONTAINS: (NODE_TYPE_ORDER, NODE_TYPE_OPERATION),
    REL_PRODUCES: (NODE_TYPE_ORDER, NODE_TYPE_PRODUCT),
    REL_REQUIRES_PROCESS: (NODE_TYPE_OPERATION, NODE_TYPE_PROCESS),
    REL_CAN_RUN_ON: (NODE_TYPE_OPERATION, NODE_TYPE_MACHINE),
    REL_NEXT_OPERATION: (NODE_TYPE_OPERATION, NODE_TYPE_OPERATION),
    REL_MADE_FROM: (NODE_TYPE_PRODUCT, NODE_TYPE_MATERIAL),
    REL_REQUIRES_TOOL: (NODE_TYPE_OPERATION, NODE_TYPE_TOOL),
    REL_HAS_CAPABILITY: (NODE_TYPE_MACHINE, NODE_TYPE_PROCESS),
}

REQUIRED_NODE_ATTRIBUTES: Dict[str, Tuple[str, ...]] = {
    NODE_TYPE_MACHINE: ("entity_id", "machine_id", "machine_name", "machine_type", "speed_factor", "hourly_cost", "power_kw", "status"),
    NODE_TYPE_PRODUCT: ("entity_id", "product_id", "product_name", "material_id", "complexity"),
    NODE_TYPE_ORDER: ("entity_id", "order_id", "product_id", "quantity", "release_time", "due_time", "priority", "order_status"),
    NODE_TYPE_OPERATION: ("entity_id", "operation_id", "order_id", "process_id", "sequence_number", "setup_time", "operation_complexity"),
    NODE_TYPE_PROCESS: ("entity_id", "process_id", "process_name", "process_category"),
    NODE_TYPE_MATERIAL: ("entity_id", "material_id", "material_name", "material_type", "hardness", "unit_cost", "unit"),
    NODE_TYPE_TOOL: ("entity_id", "tool_id", "tool_name", "tool_type", "condition_score", "compatible_process"),
}


def make_node_id(node_type: str, entity_id: str) -> str:
    """Create a globally unique prefixed graph node identifier (e.g., MACHINE:M01)."""
    if node_type not in NODE_ID_PREFIXES:
        raise ValueError(f"Unsupported node_type: {node_type!r}")
    return f"{NODE_ID_PREFIXES[node_type]}:{entity_id}"
