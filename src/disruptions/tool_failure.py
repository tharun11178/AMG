"""Tool failure dependency inspector and documented Phase 13 deferral boundary."""

from typing import Any, Dict, List

TOOL_FAILURE_STATUS = {
    "event_type": "TOOL_FAILURE",
    "implementation_status": "DEFERRED",
    "reason": (
        "V1 tools.csv tracks remaining_life and condition_score but lacks spare-tool inventory counts "
        "and tool-changeout replacement times needed for faithful replacement simulation."
    ),
}


def find_operations_requiring_tool(
    tool_id: str,
    operations: Dict[str, Dict[str, Any]],
) -> List[str]:
    """Identify operations whose required_tool_id matches tool_id."""
    return sorted(
        op_id for op_id, op in operations.items() if str(op.get("required_tool_id")) == tool_id
    )
