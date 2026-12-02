"""Iterative Genome-guided repair set builder with controlled conflict-driven scope expansion."""

from dataclasses import dataclass
from typing import Any, Dict, List, Sequence, Set, Tuple

import networkx as nx

from src.rescheduling.affected_operation_selector import OperationClassificationResult
from src.rescheduling.dependency_traversal import get_downstream_operations
from src.rescheduling.frozen_operation_manager import FrozenOperationManager
from src.rescheduling.graph_impact_analyzer import GraphImpactReport
from src.rescheduling.machine_reassignment import compute_effective_duration, find_earliest_slot
from src.rescheduling.schedule_repair import decode_repaired_schedule
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.schedule_builder import ScheduledOperation

_EPS = 1e-4


@dataclass
class RepairSetResult:
    """Final repair set after initial Genome impact mapping and conflict-driven scope expansion."""

    manager: FrozenOperationManager
    initial_repair_set: Set[str]
    final_repair_set: Set[str]
    expansion_rounds_run: int
    ordered_repair_ops: List[str]


def build_selective_repair_set(
    graph: nx.DiGraph,
    baseline_ops: Sequence[ScheduledOperation],
    impact_report: GraphImpactReport,
    classification: OperationClassificationResult,
    ctx: Dict[str, Any],
    max_expansion_rounds: int = 6,
    allow_machine_reassignment: bool = True,
) -> RepairSetResult:
    """Construct the minimal repair set and expand ONLY when hard precedence or slot barriers conflict."""
    manager = FrozenOperationManager.from_classification(baseline_ops, classification)
    initial_repair = set(manager.repair_set)
    precedence_manager: PrecedenceManager = ctx["precedence_manager"]
    estimator = ctx["estimator"]
    compat_with_scores = ctx["compat_with_scores"]
    machine_outages = impact_report.machine_outages
    scenario_id = impact_report.disruption_events[0].scenario_id if impact_report.disruption_events else "SC001"

    rounds_run = 0
    for round_idx in range(1, max_expansion_rounds + 1):
        if not manager.frozen_ops:
            break

        fixed_ops = manager.get_fixed_ops_for_selective()
        candidate_seq = sorted(
            manager.repair_set,
            key=lambda oid: (
                classification.by_operation[oid].planned_start,
                classification.by_operation[oid].planned_end,
                oid,
            ),
        )

        # Decode with CURRENT frozen operations enforced as barriers
        decoded, _ = decode_repaired_schedule(
            schedule_id="PROBE_SELECTIVE",
            scenario_id=scenario_id,
            algorithm_name="PROBE_EXPANSION",
            repair_sequence=candidate_seq,
            machine_overrides=None,
            fixed_ops=fixed_ops,
            classification=classification,
            machine_outages=machine_outages,
            ctx=ctx,
            allow_machine_reassignment=allow_machine_reassignment,
        )
        decoded_by_op = {op.operation_id: op for op in decoded.operations}

        to_unfreeze: Dict[str, Tuple[str, Set[str]]] = {}

        # Condition A: Hard precedence violation — repaired predecessor ends after frozen op's start
        for frozen_id, f_op in sorted(manager.frozen_ops.items()):
            for pred_id in precedence_manager.get_predecessors(frozen_id):
                if pred_id in decoded_by_op:
                    pred_end = float(decoded_by_op[pred_id].end_time)
                    if pred_end - _EPS > float(f_op.start_time):
                        reason = (
                            f"PRECEDENCE_CONFLICT_PREDECESSOR_{pred_id}_ENDS_AT_"
                            f"{pred_end:.2f}_AFTER_{f_op.start_time:.2f}"
                        )
                        to_unfreeze.setdefault(frozen_id, (reason, set()))[1].add(pred_id)

        # Condition B: Frozen op itself overlaps an outage window
        for frozen_id, f_op in sorted(manager.frozen_ops.items()):
            for w_s, w_e, eid in machine_outages.get(f_op.machine_id, []):
                if min(f_op.end_time, w_e) - max(f_op.start_time, w_s) > _EPS:
                    reason = f"OUTAGE_OVERLAP_{eid}_ON_{f_op.machine_id}"
                    to_unfreeze.setdefault(frozen_id, (reason, set()))[1].add(eid)

        # Condition C: True barrier collision — track busy intervals INCLUDING earlier repair ops!
        # Only unfreeze a frozen op if a repair op actually collides with that frozen slot when
        # scheduled past it (creating idle blockade) AND unblocking improves completion materially.
        if not to_unfreeze:
            unblocked_busy: Dict[str, List[Tuple[float, float]]] = {m_id: [] for m_id in ctx["machines"]}
            for m_id, outages in machine_outages.items():
                unblocked_busy[m_id].extend((w_s, w_e) for w_s, w_e, _ in outages)
            for imm_op in manager.immutable_ops.values():
                unblocked_busy[imm_op.machine_id].append((imm_op.start_time, imm_op.end_time))

            repair_decoded_ordered = sorted(
                [decoded_by_op[r_id] for r_id in candidate_seq],
                key=lambda x: (x.start_time, x.end_time, x.operation_id),
            )
            for r_dec in repair_decoded_ordered:
                r_id = r_dec.operation_id
                r_class = classification.by_operation[r_id]
                pred_ready = max(
                    [float(decoded_by_op[p].end_time) for p in precedence_manager.get_predecessors(r_id) if p in decoded_by_op]
                    + [impact_report.rescheduling_time, float(ctx["orders"][r_class.order_id]["release_time"])]
                )
                target_m = r_dec.machine_id
                dur, _ = compute_effective_duration(
                    op_id=r_id,
                    candidate_machine=target_m,
                    planned_machine=r_class.planned_machine_id,
                    op_status=r_class.status,
                    remaining_if_same_machine=r_class.remaining_work_if_same_machine,
                    extra_delay=r_class.extra_delay,
                    estimator=estimator,
                    baseline_duration=r_class.planned_duration,
                )
                unblocked_start = find_earliest_slot(unblocked_busy[target_m], pred_ready, dur)
                unblocked_end = round(unblocked_start + dur, 4)

                # If frozen barrier(s) forced this repair op at least 1.0m later than its unblocked slot,
                # check which frozen op overlapped [unblocked_start, unblocked_end] on target_m!
                if r_dec.end_time - unblocked_end > 1.0:
                    for frozen_id, f_op in sorted(manager.frozen_ops.items()):
                        if f_op.machine_id != target_m:
                            continue
                        if min(unblocked_end, f_op.end_time) - max(unblocked_start, f_op.start_time) > _EPS:
                            if r_class.planned_end <= f_op.start_time + _EPS or len(compat_with_scores[r_id]) == 1:
                                reason = f"MACHINE_BARRIER_COLLISION_WITH_{r_id}_ON_{target_m}"
                                to_unfreeze.setdefault(frozen_id, (reason, set()))[1].add(r_id)

                unblocked_busy[target_m].append((r_dec.start_time, r_dec.end_time))

        if not to_unfreeze:
            break

        rounds_run = round_idx
        for frozen_id, (reason, causes) in sorted(to_unfreeze.items()):
            manager.unfreeze_operations(
                [frozen_id],
                expansion_round=round_idx,
                reason=reason,
                conflicting_with=sorted(causes),
            )
            downstream = get_downstream_operations(graph, frozen_id, include_self=False)
            downstream_frozen = [d for d in sorted(downstream) if d in manager.frozen_ops]
            if downstream_frozen:
                manager.unfreeze_operations(
                    downstream_frozen,
                    expansion_round=round_idx,
                    reason=f"DOWNSTREAM_OF_UNFROZEN_{frozen_id}",
                    conflicting_with=[frozen_id],
                )

    ordered_repair = sorted(
        manager.repair_set,
        key=lambda oid: (
            classification.by_operation[oid].planned_start,
            classification.by_operation[oid].planned_end,
            oid,
        ),
    )
    return RepairSetResult(
        manager=manager,
        initial_repair_set=initial_repair,
        final_repair_set=set(manager.repair_set),
        expansion_rounds_run=rounds_run,
        ordered_repair_ops=ordered_repair,
    )
