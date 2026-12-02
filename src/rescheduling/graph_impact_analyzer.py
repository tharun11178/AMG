"""Genome-guided disruption impact mapping over schedules, outages, and dependencies."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

import networkx as nx

from src.disruptions.disruption_event import DisruptionEvent
from src.rescheduling.dependency_traversal import (
    get_compatible_machines_from_graph,
    get_downstream_operations,
)
from src.scheduling.schedule_builder import ScheduledOperation

_EPS = 1e-6


@dataclass(frozen=True)
class OperationImpactRecord:
    """Traceable Genome impact record for one scheduled operation."""

    operation_id: str
    order_id: str
    planned_machine_id: str
    planned_start: float
    planned_end: float
    directly_affected: bool
    precedence_dependent: bool
    same_machine_queued: bool
    graph_impact_hops: Optional[int]
    impact_reason: str
    triggering_events: Tuple[str, ...]
    compatible_machine_count: int
    alternate_machines: Tuple[str, ...]


@dataclass
class GraphImpactReport:
    """Complete Manufacturing Genome impact map at rescheduling decision time."""

    rescheduling_time: float
    interruption_policy: str
    disruption_events: List[DisruptionEvent]
    machine_outages: Dict[str, List[Tuple[float, float, str]]]
    processing_delays: Dict[str, List[Tuple[float, str]]]
    directly_affected_ops: Set[str]
    precedence_dependent_ops: Set[str]
    same_machine_downstream_ops: Set[str]
    impacted_ops: Set[str]
    unaffected_ops: Set[str]
    impact_records: Dict[str, OperationImpactRecord] = field(default_factory=dict)


def _overlaps_window(op_start: float, op_end: float, win_start: float, win_end: float) -> bool:
    """Check positive-length interval overlap between [op_start, op_end] and [win_start, win_end]."""
    return min(op_end, win_end) - max(op_start, win_start) > _EPS


def analyze_graph_disruption_impact(
    graph: nx.DiGraph,
    baseline_ops: Sequence[ScheduledOperation],
    events: Sequence[DisruptionEvent],
    rescheduling_time: float,
    interruption_policy: str = "PREEMPTIVE_RESUME",
) -> GraphImpactReport:
    """Map disruption events onto scheduled operations and traverse Manufacturing Genome dependencies."""
    by_op: Dict[str, ScheduledOperation] = {op.operation_id: op for op in baseline_ops}
    machine_outages: Dict[str, List[Tuple[float, float, str]]] = {}
    processing_delays: Dict[str, List[Tuple[float, str]]] = {}

    directly_affected: Set[str] = set()
    event_causes: Dict[str, Set[str]] = {op_id: set() for op_id in by_op}
    direct_reasons: Dict[str, str] = {}

    # 1. Extract machine outage windows & processing delays, flagging directly impacted ops
    for ev in sorted(events, key=lambda e: (e.event_start_time, e.event_id)):
        ev_start = float(ev.event_start_time)
        ev_end = float(ev.recovery_time if ev.recovery_time is not None else ev_start + ev.event_duration)

        if ev.event_type in ("MACHINE_BREAKDOWN", "MACHINE_DOWNTIME", "MAINTENANCE") and ev.machine_id:
            machine_outages.setdefault(ev.machine_id, []).append((ev_start, ev_end, ev.event_id))
            for op in baseline_ops:
                if op.machine_id != ev.machine_id:
                    continue
                # If NON_PREEMPTIVE and op started strictly before outage start, it completes undisturbed
                if interruption_policy == "NON_PREEMPTIVE" and op.start_time < ev_start - _EPS and op.end_time > ev_start:
                    # Wait: breakdown takes hold cleanly right after current op finishes under NON_PREEMPTIVE,
                    # so this running op itself finishes at planned_end and outage pushes queued ops on this machine.
                    continue
                if _overlaps_window(op.start_time, op.end_time, ev_start, ev_end):
                    directly_affected.add(op.operation_id)
                    event_causes[op.operation_id].add(ev.event_id)
                    direct_reasons[op.operation_id] = f"DIRECT_{ev.event_type}"

        elif ev.event_type == "PROCESSING_DELAY" and ev.operation_id and ev.operation_id in by_op:
            op = by_op[ev.operation_id]
            processing_delays.setdefault(ev.operation_id, []).append((float(ev.event_duration), ev.event_id))
            # Delay impacts op if not cleanly finished prior to rescheduling_time even after delay
            if op.end_time + float(ev.event_duration) > rescheduling_time + _EPS or op.start_time >= ev_start - _EPS:
                directly_affected.add(ev.operation_id)
                event_causes[ev.operation_id].add(ev.event_id)
                direct_reasons[op.operation_id] = "DIRECT_PROCESSING_DELAY"

    # Sort machine outage intervals
    for m_id in machine_outages:
        machine_outages[m_id].sort()

    # For NON_PREEMPTIVE breakdowns running past planned_end, shift effective outage window start
    # in machine_outages if needed? Wait: keep canonical outage windows exact; NON_PREEMPTIVE simply doesn't
    # preempt already-started ops, while rescheduling of queued ops respects max(in_flight_end, ev_end).

    # 2. Traverse Genome REL_NEXT_OPERATION downstream from every directly affected op
    min_hops: Dict[str, int] = {op_id: 0 for op_id in directly_affected}
    precedence_dependent: Set[str] = set()

    for root_op in sorted(directly_affected):
        downstream = get_downstream_operations(graph, root_op, include_self=False)
        for dep_op, hops in downstream.items():
            if dep_op not in by_op:
                continue
            precedence_dependent.add(dep_op)
            event_causes[dep_op].update(event_causes[root_op])
            if dep_op not in min_hops or hops < min_hops[dep_op]:
                min_hops[dep_op] = hops

    # 3. Also flag same-machine operations scheduled AFTER a directly disrupted op or outage on that machine
    # when the outage overlaps or pushes the earlier queued slot (direct machine queue propagation).
    same_machine_downstream: Set[str] = set()
    for m_id, outages in machine_outages.items():
        earliest_outage_start = min(w[0] for w in outages)
        latest_outage_end = max(w[1] for w in outages)
        m_ops = sorted(
            [op for op in baseline_ops if op.machine_id == m_id and op.end_time > rescheduling_time - _EPS],
            key=lambda x: (x.start_time, x.end_time),
        )
        chain_pushed = False
        prev_effective_end = 0.0
        for op in m_ops:
            extra_delay = sum(d for d, _ in processing_delays.get(op.operation_id, []))
            if op.operation_id in directly_affected:
                chain_pushed = True
                prev_effective_end = max(op.end_time + extra_delay, latest_outage_end)
                continue
            if chain_pushed and op.start_time < prev_effective_end - _EPS and op.start_time >= rescheduling_time - _EPS:
                same_machine_downstream.add(op.operation_id)
                for _, _, eid in outages:
                    if _ < prev_effective_end:
                        event_causes[op.operation_id].add(eid)
                prev_effective_end = max(prev_effective_end, op.end_time + extra_delay)
            elif op.start_time >= earliest_outage_start and op.start_time < latest_outage_end:
                same_machine_downstream.add(op.operation_id)
                chain_pushed = True
                prev_effective_end = max(latest_outage_end, op.end_time)

    # Propagate precedence downstream from same_machine_downstream too
    for queued_op in sorted(same_machine_downstream):
        if queued_op not in min_hops:
            min_hops[queued_op] = 1
        downstream = get_downstream_operations(graph, queued_op, include_self=False)
        for dep_op, hops in downstream.items():
            if dep_op not in by_op:
                continue
            precedence_dependent.add(dep_op)
            event_causes[dep_op].update(event_causes[queued_op])
            total_hops = min_hops[queued_op] + hops
            if dep_op not in min_hops or total_hops < min_hops[dep_op]:
                min_hops[dep_op] = total_hops

    impacted_all = directly_affected | precedence_dependent | same_machine_downstream
    unaffected_all = set(by_op.keys()) - impacted_all

    impact_records: Dict[str, OperationImpactRecord] = {}
    for op_id, op in sorted(by_op.items()):
        compat = get_compatible_machines_from_graph(graph, op_id)
        alts = tuple(c["machine_id"] for c in compat if c["machine_id"] != op.machine_id)
        is_direct = op_id in directly_affected
        is_prec = op_id in precedence_dependent
        is_queue = op_id in same_machine_downstream
        if is_direct:
            reason = direct_reasons.get(op_id, "DIRECT_DISRUPTION")
        elif is_queue and is_prec:
            reason = "SAME_MACHINE_QUEUE_AND_PRECEDENCE_DEPENDENT"
        elif is_queue:
            reason = "SAME_MACHINE_QUEUE_PUSHED"
        elif is_prec:
            reason = "GENOME_PRECEDENCE_DEPENDENT"
        else:
            reason = "UNAFFECTED"

        impact_records[op_id] = OperationImpactRecord(
            operation_id=op_id,
            order_id=op.order_id,
            planned_machine_id=op.machine_id,
            planned_start=round(float(op.start_time), 4),
            planned_end=round(float(op.end_time), 4),
            directly_affected=is_direct,
            precedence_dependent=is_prec,
            same_machine_queued=is_queue,
            graph_impact_hops=min_hops.get(op_id),
            impact_reason=reason,
            triggering_events=tuple(sorted(event_causes.get(op_id, set()))),
            compatible_machine_count=len(compat),
            alternate_machines=alts,
        )

    return GraphImpactReport(
        rescheduling_time=round(float(rescheduling_time), 4),
        interruption_policy=interruption_policy,
        disruption_events=list(events),
        machine_outages=machine_outages,
        processing_delays=processing_delays,
        directly_affected_ops=directly_affected,
        precedence_dependent_ops=precedence_dependent,
        same_machine_downstream_ops=same_machine_downstream,
        impacted_ops=impacted_all,
        unaffected_ops=unaffected_all,
        impact_records=impact_records,
    )
