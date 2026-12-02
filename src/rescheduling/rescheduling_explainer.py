"""Human-readable and structured decision audit explainer for Phase 14 Selective Rescheduling."""

from typing import Any, Dict, List

from src.rescheduling.schedule_change_analyzer import ScheduleDiffSummary
from src.rescheduling.selective_rescheduler import SelectiveReschedulingResult


def build_rescheduling_explanations(
    experiment_id: str,
    scenario_id: str,
    selective_result: SelectiveReschedulingResult,
    selective_diff: ScheduleDiffSummary,
) -> List[Dict[str, Any]]:
    """Produce one traceable explanation record per operation explaining selective repair actions."""
    impact = selective_result.impact_report
    cls_map = selective_result.classification.by_operation
    manager = selective_result.repair_set_result.manager
    unfreeze_map = {rec.operation_id: rec for rec in manager.unfreeze_history}
    reassign_reasons = selective_result.optimization_outcome.reassignment_reasons
    diff_by_op = {r.operation_id: r for r in selective_diff.records}

    records: List[Dict[str, Any]] = []
    for op_id in sorted(cls_map):
        c = cls_map[op_id]
        imp = impact.impact_records[op_id]
        d = diff_by_op[op_id]
        unf = unfreeze_map.get(op_id)

        if op_id in manager.immutable_ops:
            final_role = "IMMUTABLE_" + c.status
            decision_explanation = c.classification_reason
        elif op_id in manager.frozen_ops:
            final_role = "FROZEN_UNCHANGED"
            decision_explanation = (
                "No direct disruption, Genome precedence impact, or slot collision; preserved strictly at planned slot."
            )
        elif unf is not None:
            final_role = f"UNFROZEN_EXPANSION_R{unf.expansion_round}"
            decision_explanation = (
                f"Initially frozen, then unfrozen in round {unf.expansion_round} ({unf.unfreeze_reason}). "
                f"Machine action: {reassign_reasons.get(op_id, 'REPAIRED')}."
            )
        else:
            final_role = "INITIAL_REPAIR_SET"
            decision_explanation = (
                f"Selected by Genome impact ({imp.impact_reason}, hops={imp.graph_impact_hops}). "
                f"Classification: {c.classification_reason}. Machine action: {reassign_reasons.get(op_id, 'REPAIRED')}."
            )

        records.append(
            {
                "experiment_id": experiment_id,
                "scenario_id": scenario_id,
                "operation_id": op_id,
                "order_id": c.order_id,
                "initial_status": c.status,
                "final_repair_role": final_role,
                "directly_affected": imp.directly_affected,
                "precedence_dependent": imp.precedence_dependent,
                "same_machine_queued": imp.same_machine_queued,
                "graph_impact_hops": imp.graph_impact_hops if imp.graph_impact_hops is not None else -1,
                "triggering_events": ",".join(imp.triggering_events),
                "old_machine_id": d.old_machine_id,
                "new_machine_id": d.new_machine_id,
                "old_start_time": d.old_start_time,
                "new_start_time": d.new_start_time,
                "old_end_time": d.old_end_time,
                "new_end_time": d.new_end_time,
                "start_shift": d.start_shift,
                "moved_operation": d.moved_operation,
                "machine_changed": d.machine_changed,
                "explanation": decision_explanation,
            }
        )
    return records
