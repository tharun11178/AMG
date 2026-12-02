"""Flexible Job Shop (FJSP) operation-machine compatibility generator."""

import random
from typing import Any, Dict, List, Tuple

# Deterministic capability matrix mapping (process_id, machine_type) -> (capability_level, base_score).
# PRC001 (Cutting) & PRC006 (Inspection) use provisional 4-machine mappings documented in Phase 4 assumptions.
PROCESS_MACHINE_CAPABILITIES: Dict[Tuple[str, str], Tuple[int, float]] = {
    ("PRC001", "Milling"): (1, 0.72),
    ("PRC001", "Turning"): (1, 0.75),
    ("PRC002", "Turning"): (3, 0.95),
    ("PRC003", "Milling"): (3, 0.95),
    ("PRC004", "Drilling"): (3, 0.95),
    ("PRC004", "Milling"): (2, 0.78),
    ("PRC005", "Grinding"): (3, 0.95),
    ("PRC006", "Milling"): (1, 0.72),
    ("PRC006", "Grinding"): (1, 0.75),
}


def generate_machine_compatibility(
    operations: List[Dict[str, Any]],
    machines: List[Dict[str, Any]],
    rng: random.Random,
) -> List[Dict[str, Any]]:
    """Generate operation_machine_compatibility records strictly from process capabilities."""
    rows: List[Dict[str, Any]] = []

    for op in operations:
        op_id = str(op["operation_id"])
        process_id = str(op["process_id"])
        op_complexity = int(op["operation_complexity"])

        compatible_count = 0
        for machine in machines:
            machine_id = str(machine["machine_id"])
            machine_type = str(machine["machine_type"])
            capability = PROCESS_MACHINE_CAPABILITIES.get((process_id, machine_type))

            if capability is None:
                rows.append(
                    {
                        "operation_id": op_id,
                        "machine_id": machine_id,
                        "compatible": False,
                        "compatibility_score": 0.0,
                        "capability_level": 0,
                    }
                )
            else:
                compatible_count += 1
                cap_level, base_score = capability
                jitter = rng.uniform(-0.03, 0.03)
                complexity_adj = -0.02 * max(0, op_complexity - 3) if cap_level < 3 else 0.0
                score = round(max(0.50, min(0.99, base_score + jitter + complexity_adj)), 2)
                rows.append(
                    {
                        "operation_id": op_id,
                        "machine_id": machine_id,
                        "compatible": True,
                        "compatibility_score": score,
                        "capability_level": int(cap_level),
                    }
                )

        if compatible_count == 0:
            raise ValueError(f"Operation {op_id} ({process_id}) has no compatible machine in factory.")

    return rows
