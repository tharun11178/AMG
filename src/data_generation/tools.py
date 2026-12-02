"""Synthetic tool inventory master data generator."""

import random
from typing import Any, Dict, List

BASE_TOOLS: List[Dict[str, str]] = [
    {"tool_id": "T001", "tool_name": "Stock Roughing Cutter", "tool_type": "Cutter", "compatible_process": "PRC001"},
    {"tool_id": "T002", "tool_name": "Carbide Turning Insert", "tool_type": "Insert", "compatible_process": "PRC002"},
    {"tool_id": "T003", "tool_name": "Carbide End Mill", "tool_type": "Cutter", "compatible_process": "PRC003"},
    {"tool_id": "T004", "tool_name": "HSS Twist Drill", "tool_type": "DrillBit", "compatible_process": "PRC004"},
    {"tool_id": "T005", "tool_name": "Carbide Indexable Drill", "tool_type": "DrillBit", "compatible_process": "PRC004"},
    {"tool_id": "T006", "tool_name": "Precision Grinding Wheel", "tool_type": "GrindWheel", "compatible_process": "PRC005"},
    {"tool_id": "T007", "tool_name": "Touch Probe Gauge", "tool_type": "Gauge", "compatible_process": "PRC006"},
    {"tool_id": "T008", "tool_name": "Face Mill Cutter", "tool_type": "Cutter", "compatible_process": "PRC003"},
]


def generate_tools(rng: random.Random) -> List[Dict[str, Any]]:
    """Generate tools records with seeded simulated condition scores and remaining life."""
    rows: List[Dict[str, Any]] = []
    for base in BASE_TOOLS:
        condition = round(rng.uniform(0.72, 0.99), 2)
        remaining_life = round(condition * rng.uniform(95.0, 180.0), 1)
        rows.append(
            {
                "tool_id": base["tool_id"],
                "tool_name": base["tool_name"],
                "tool_type": base["tool_type"],
                "condition_score": condition,
                "remaining_life": remaining_life,
                "compatible_process": base["compatible_process"],
            }
        )
    return rows
