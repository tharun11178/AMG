"""Manual & reproducible synthetic random disruption event generators."""

import random
from typing import Dict, List, Optional, Sequence, Set, Tuple

from src.disruptions.disruption_config import SUPPORTED_EVENT_TYPES, SUPPORTED_SEVERITIES
from src.disruptions.disruption_event import DisruptionEvent
from src.disruptions.machine_breakdown import create_machine_breakdown_event
from src.disruptions.machine_downtime import create_machine_downtime_event
from src.disruptions.maintenance_event import create_maintenance_event
from src.disruptions.processing_delay import create_processing_delay_event


def build_manual_disruptions(
    specs: Sequence[Dict[str, object]],
    valid_machines: Set[str],
    valid_operations: Set[str],
    scenario_id: str = "SC001",
) -> List[DisruptionEvent]:
    """Create and validate manually configured disruption events from dict specifications."""
    events: List[DisruptionEvent] = []
    for idx, spec in enumerate(specs, start=1):
        eid = str(spec.get("event_id") or f"E{idx:03d}")
        etype = str(spec["event_type"]).upper().strip()
        sev = str(spec.get("severity", "HIGH")).upper().strip()
        start_t = float(spec["start_time"])  # type: ignore[arg-type]
        dur = float(spec["duration"])  # type: ignore[arg-type]
        desc = str(spec.get("description", "")) if spec.get("description") else None
        scen = str(spec.get("scenario_id", scenario_id))

        if etype == "MACHINE_BREAKDOWN":
            ev = create_machine_breakdown_event(
                eid, scen, str(spec["machine_id"]), start_t, dur, sev, desc, generation_method="manual"
            )
        elif etype == "MACHINE_DOWNTIME":
            ev = create_machine_downtime_event(
                eid, scen, str(spec["machine_id"]), start_t, dur, sev, desc, generation_method="manual"
            )
        elif etype == "MAINTENANCE":
            m_type = str(spec.get("maintenance_type", "UNPLANNED_PM"))
            ev = create_maintenance_event(
                eid, scen, str(spec["machine_id"]), start_t, dur, m_type, sev, desc, generation_method="manual"
            )
        elif etype == "PROCESSING_DELAY":
            op_id = str(spec["operation_id"])
            m_id = str(spec["machine_id"]) if spec.get("machine_id") else None
            ev = create_processing_delay_event(
                eid, scen, op_id, start_t, dur, m_id, sev, desc, generation_method="manual"
            )
        else:
            ev = DisruptionEvent(
                event_id=eid,
                scenario_id=scen,
                event_type=etype,
                event_start_time=start_t,
                event_duration=dur,
                severity=sev,
                machine_id=str(spec["machine_id"]) if spec.get("machine_id") else None,
                operation_id=str(spec["operation_id"]) if spec.get("operation_id") else None,
                description=desc or "",
                generation_method="manual",
            )
        ev.validate_references(valid_machines, valid_operations)
        events.append(ev)

    return sorted(events, key=lambda e: (e.event_start_time, e.event_id))


def generate_random_disruptions(
    num_disruptions: int,
    scenario_id: str,
    candidate_machines: Sequence[str],
    candidate_operations: Sequence[str],
    event_types: Sequence[str] = SUPPORTED_EVENT_TYPES,
    start_time_range: Tuple[float, float] = (30.0, 300.0),
    duration_range: Tuple[float, float] = (20.0, 90.0),
    severity_weights: Optional[Dict[str, float]] = None,
    random_seed: int = 42,
    operation_planned_windows: Optional[Dict[str, Tuple[float, float, str]]] = None,
) -> List[DisruptionEvent]:
    """Generate reproducible synthetic disruption events under explicit configurable assumptions."""
    if num_disruptions < 0:
        raise ValueError("num_disruptions cannot be negative.")
    if not candidate_machines:
        raise ValueError("candidate_machines cannot be empty.")

    invalid_types = [t for t in event_types if t.upper() not in SUPPORTED_EVENT_TYPES]
    if invalid_types:
        raise ValueError(f"Unsupported or deferred event types requested for generation: {invalid_types}")

    rng = random.Random(random_seed)
    severities = list(SUPPORTED_SEVERITIES)
    weights = [
        float((severity_weights or {}).get(sev, w))
        for sev, w in zip(severities, (0.20, 0.40, 0.30, 0.10))
    ]

    valid_m_set = set(candidate_machines)
    valid_op_set = set(candidate_operations)
    sorted_machines = sorted(valid_m_set)
    sorted_ops = sorted(valid_op_set)

    generated: List[DisruptionEvent] = []
    for idx in range(1, num_disruptions + 1):
        eid = f"E{idx:03d}"
        etype = rng.choice(list(event_types)).upper()
        sev = rng.choices(severities, weights=weights, k=1)[0]
        start_t = round(rng.uniform(float(start_time_range[0]), float(start_time_range[1])), 2)
        dur = round(rng.uniform(float(duration_range[0]), float(duration_range[1])), 2)

        if etype == "PROCESSING_DELAY":
            if not sorted_ops:
                raise ValueError("Cannot generate PROCESSING_DELAY without candidate operations.")
            op_id = rng.choice(sorted_ops)
            if operation_planned_windows and op_id in operation_planned_windows:
                p_start, _, p_machine = operation_planned_windows[op_id]
                # Trigger delay either at start or partway through planned op window
                start_t = round(p_start, 2)
                m_id: Optional[str] = p_machine
            else:
                m_id = None
            dur = round(rng.uniform(max(5.0, duration_range[0] * 0.25), min(40.0, duration_range[1] * 0.5)), 2)
            ev = create_processing_delay_event(
                eid,
                scenario_id,
                op_id,
                start_t,
                dur,
                machine_id=m_id,
                severity=sev,
                description=f"[SYNTHETIC seed={random_seed}] Processing delay +{dur} min on {op_id}.",
                generation_method="synthetic_random",
                random_seed=random_seed,
            )
        elif etype == "MACHINE_BREAKDOWN":
            m_id = rng.choice(sorted_machines)
            ev = create_machine_breakdown_event(
                eid,
                scenario_id,
                m_id,
                start_t,
                dur,
                severity=sev,
                description=f"[SYNTHETIC seed={random_seed}] Breakdown on {m_id} at {start_t} min for {dur} min.",
                generation_method="synthetic_random",
                random_seed=random_seed,
            )
        elif etype == "MACHINE_DOWNTIME":
            m_id = rng.choice(sorted_machines)
            ev = create_machine_downtime_event(
                eid,
                scenario_id,
                m_id,
                start_t,
                dur,
                severity=sev,
                description=f"[SYNTHETIC seed={random_seed}] Unexpected downtime on {m_id} for {dur} min.",
                generation_method="synthetic_random",
                random_seed=random_seed,
            )
        else:  # MAINTENANCE
            m_id = rng.choice(sorted_machines)
            ev = create_maintenance_event(
                eid,
                scenario_id,
                m_id,
                start_t,
                dur,
                maintenance_type="UNPLANNED_PM",
                severity=sev,
                description=f"[SYNTHETIC seed={random_seed}] Maintenance outage on {m_id} for {dur} min.",
                generation_method="synthetic_random",
                random_seed=random_seed,
            )

        ev.validate_references(valid_m_set, valid_op_set)
        generated.append(ev)

    return sorted(generated, key=lambda e: (e.event_start_time, e.event_id))
