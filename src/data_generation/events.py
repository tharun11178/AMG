"""Synthetic machine and disruption event generator."""

import random
from typing import Any, Dict, List

_EVENT_DESCRIPTIONS: Dict[str, List[str]] = {
    "BREAKDOWN": [
        "Unexpected spindle motor trip during machining",
        "Servo drive overload fault",
        "Hydraulic chuck pressure drop",
    ],
    "MAINTENANCE": [
        "Scheduled preventive lubrication and alignment check",
        "Coolant tank flush and filter replacement",
    ],
    "TOOL_FAILURE": [
        "Premature cutting edge chipping detected",
        "Tool wear limit exceeded mid-batch",
    ],
    "MATERIAL_DELAY": [
        "Raw bar/plate stock delivery delayed at receiving bay",
        "Upstream material inspection hold",
    ],
    "REPAIR": [
        "Technician repair completed and calibration verified",
    ],
}


def generate_machine_events(
    num_events: int,
    num_scenarios: int,
    machines: List[Dict[str, Any]],
    rng: random.Random,
) -> List[Dict[str, Any]]:
    """Generate machine_events records prioritizing BREAKDOWN disruption scenarios."""
    if num_events == 0:
        return []

    machine_ids = [str(m["machine_id"]) for m in machines]
    scenario_ids = [f"SC{idx:03d}" for idx in range(1, num_scenarios + 1)]
    rows: List[Dict[str, Any]] = []

    idx = 1
    while len(rows) < num_events:
        scenario_id = scenario_ids[len(rows) % len(scenario_ids)]
        event_type = rng.choices(
            ["BREAKDOWN", "MAINTENANCE", "TOOL_FAILURE", "MATERIAL_DELAY"],
            weights=[0.60, 0.15, 0.15, 0.10],
            k=1,
        )[0]
        machine_id = None if event_type == "MATERIAL_DELAY" else rng.choice(machine_ids)
        start_time = float(rng.randint(2, 23) * 15)

        if event_type == "BREAKDOWN":
            duration = float(rng.randint(3, 8) * 15)
            severity = rng.choices(["MEDIUM", "HIGH", "CRITICAL"], weights=[0.30, 0.50, 0.20], k=1)[0]
        elif event_type == "MAINTENANCE":
            duration = float(rng.randint(2, 4) * 15)
            severity = "LOW"
        elif event_type == "TOOL_FAILURE":
            duration = float(rng.randint(1, 4) * 15)
            severity = rng.choices(["MEDIUM", "HIGH"], weights=[0.60, 0.40], k=1)[0]
        else:
            duration = float(rng.randint(2, 6) * 15)
            severity = rng.choices(["MEDIUM", "HIGH"], weights=[0.55, 0.45], k=1)[0]

        desc = rng.choice(_EVENT_DESCRIPTIONS[event_type])
        rows.append(
            {
                "event_id": f"E{idx:03d}",
                "machine_id": machine_id,
                "event_type": event_type,
                "start_time": start_time,
                "duration": duration,
                "severity": severity,
                "description": desc,
                "scenario_id": scenario_id,
            }
        )
        idx += 1

        if event_type == "BREAKDOWN" and len(rows) < num_events and rng.random() < 0.35:
            rows.append(
                {
                    "event_id": f"E{idx:03d}",
                    "machine_id": machine_id,
                    "event_type": "REPAIR",
                    "start_time": start_time + duration,
                    "duration": 0.0,
                    "severity": "LOW",
                    "description": f"{_EVENT_DESCRIPTIONS['REPAIR'][0]} for {machine_id}",
                    "scenario_id": scenario_id,
                }
            )
            idx += 1

    return rows[:num_events]
