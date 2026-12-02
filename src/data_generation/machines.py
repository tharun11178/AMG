"""Synthetic machine master data generator."""

import random
from typing import Any, Dict, List

# Simulated Phase 1/3 baseline machine definitions (not real industrial data).
BASE_MACHINES: List[Dict[str, Any]] = [
    {
        "machine_id": "M01",
        "machine_name": "CNC Milling",
        "machine_type": "Milling",
        "speed_factor": 1.0,
        "hourly_cost": 500.0,
        "power_kw": 8.0,
        "reliability": 0.95,
        "availability": 0.98,
        "machine_age": 5,
        "status": "IDLE",
    },
    {
        "machine_id": "M02",
        "machine_name": "CNC Lathe",
        "machine_type": "Turning",
        "speed_factor": 1.1,
        "hourly_cost": 450.0,
        "power_kw": 7.0,
        "reliability": 0.96,
        "availability": 0.97,
        "machine_age": 4,
        "status": "IDLE",
    },
    {
        "machine_id": "M03",
        "machine_name": "Drilling Machine",
        "machine_type": "Drilling",
        "speed_factor": 0.9,
        "hourly_cost": 250.0,
        "power_kw": 4.0,
        "reliability": 0.94,
        "availability": 0.96,
        "machine_age": 7,
        "status": "IDLE",
    },
    {
        "machine_id": "M04",
        "machine_name": "Grinding Machine",
        "machine_type": "Grinding",
        "speed_factor": 1.0,
        "hourly_cost": 350.0,
        "power_kw": 5.0,
        "reliability": 0.95,
        "availability": 0.98,
        "machine_age": 6,
        "status": "IDLE",
    },
]

_TYPE_TEMPLATES: List[Dict[str, Any]] = [
    {"machine_type": "Milling", "label": "CNC Milling", "cost": 500.0, "power": 8.0},
    {"machine_type": "Turning", "label": "CNC Lathe", "cost": 450.0, "power": 7.0},
    {"machine_type": "Drilling", "label": "Drilling Machine", "cost": 250.0, "power": 4.0},
    {"machine_type": "Grinding", "label": "Grinding Machine", "cost": 350.0, "power": 5.0},
]


def generate_machines(num_machines: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Generate machines records matching Phase 3 schema."""
    rows: List[Dict[str, Any]] = [dict(row) for row in BASE_MACHINES[:num_machines]]

    for idx in range(len(rows) + 1, num_machines + 1):
        template = _TYPE_TEMPLATES[(idx - 1) % len(_TYPE_TEMPLATES)]
        speed = round(rng.uniform(0.85, 1.25), 2)
        cost_scale = 0.9 + 0.25 * (speed - 0.85) + rng.uniform(-0.05, 0.05)
        rows.append(
            {
                "machine_id": f"M{idx:02d}",
                "machine_name": f"{template['label']} #{idx}",
                "machine_type": template["machine_type"],
                "speed_factor": speed,
                "hourly_cost": round(float(template["cost"]) * cost_scale, 2),
                "power_kw": round(float(template["power"]) * rng.uniform(0.9, 1.15), 2),
                "reliability": round(rng.uniform(0.90, 0.98), 3),
                "availability": round(rng.uniform(0.93, 0.99), 3),
                "machine_age": rng.randint(1, 11),
                "status": "IDLE",
            }
        )

    return rows
