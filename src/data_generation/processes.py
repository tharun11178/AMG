"""Synthetic manufacturing process master data generator."""

from typing import Any, Dict, List

# Core 6 manufacturing processes defined in Phase 1 and Phase 3.
BASE_PROCESSES: List[Dict[str, Any]] = [
    {
        "process_id": "PRC001",
        "process_name": "Cutting",
        "process_category": "Preparation",
        "description": "Cutting raw stock to rough blank dimensions.",
    },
    {
        "process_id": "PRC002",
        "process_name": "Turning",
        "process_category": "Material Removal",
        "description": "Rotational shaping of cylindrical surfaces and faces.",
    },
    {
        "process_id": "PRC003",
        "process_name": "Milling",
        "process_category": "Material Removal",
        "description": "Multi-point rotary cutting of flat faces, slots, and pockets.",
    },
    {
        "process_id": "PRC004",
        "process_name": "Drilling",
        "process_category": "Material Removal",
        "description": "Hole creation and precision bore processing.",
    },
    {
        "process_id": "PRC005",
        "process_name": "Grinding",
        "process_category": "Finishing",
        "description": "Abrasive surface finishing for tight dimensional tolerances.",
    },
    {
        "process_id": "PRC006",
        "process_name": "Inspection",
        "process_category": "Quality Assurance",
        "description": "Dimensional and visual verification before part release.",
    },
]


def generate_processes() -> List[Dict[str, Any]]:
    """Return processes records matching Phase 3 schema."""
    return [dict(row) for row in BASE_PROCESSES]
