"""Normal vs Disrupted factory impact analyzer (scheduling, machine, operation, cost & energy)."""

from typing import Any, Dict, List


def compute_disruption_impact(
    experiment_id: str,
    schedule_id: str,
    schedule_source: str,
    interruption_policy: str,
    baseline_result: Dict[str, Any],
    disrupted_result: Dict[str, Any],
    affected_operations: List[Dict[str, Any]],
    affected_orders: List[Dict[str, Any]],
    machines_meta: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Compare identical-schedule normal vs disrupted simulation outcomes accurately without double counting.

    Cost & energy use accumulated active machine busy time (hourly_cost * busy_hours,
    power_kw * busy_hours), so offline idle outage periods do NOT double-count active machining power,
    while RESTART scrap rework and PROCESSING_DELAY duration extensions genuinely add cost & energy.
    """
    b_m = baseline_result["metrics"]
    d_m = disrupted_result["metrics"]

    b_state = baseline_result["factory_state"]
    d_state = disrupted_result["factory_state"]

    # Machine downtime & recovery from DisruptableMachineState
    total_downtime = sum(getattr(m, "accumulated_downtime", 0.0) for m in d_state.machines.values())
    total_maint = sum(getattr(m, "accumulated_maintenance_time", 0.0) for m in d_state.machines.values())
    total_recovery = sum(getattr(m, "accumulated_recovery_time", 0.0) for m in d_state.machines.values())
    total_rework = sum(getattr(m, "wasted_rework_time", 0.0) for m in d_state.machines.values())

    def _calc_cost_energy(state: Any) -> Dict[str, float]:
        cost = 0.0
        energy = 0.0
        for m_id, m_st in state.machines.items():
            busy_hr = float(m_st.accumulated_busy_time) / 60.0
            meta = machines_meta[m_id]
            cost += float(meta["hourly_cost"]) * busy_hr
            energy += float(meta["power_kw"]) * busy_hr
        return {"cost": round(cost, 2), "energy": round(energy, 4)}

    b_ce = _calc_cost_energy(b_state)
    d_ce = _calc_cost_energy(d_state)

    direct_ops = sum(1 for r in affected_operations if r["impact_type"] == "DIRECTLY_AFFECTED")
    indirect_ops = sum(1 for r in affected_operations if r["impact_type"] == "INDIRECTLY_AFFECTED")
    affected_ops_cnt = direct_ops + indirect_ops
    delayed_orders_cnt = sum(1 for r in affected_orders if r["order_affected"])
    newly_tardy_orders = sum(
        1
        for r in affected_orders
        if (r["disrupted_tardiness"] or 0.0) > 1e-4 and (r["planned_tardiness"] or 0.0) <= 1e-4
    )

    max_op_delay = max((float(r["delay_duration"]) for r in affected_operations), default=0.0)
    mean_op_delay = (
        sum(float(r["delay_duration"]) for r in affected_operations) / max(1, len(affected_operations))
    )

    makespan_inc = round(d_m.makespan - b_m.makespan, 4)
    makespan_pct = round(100.0 * makespan_inc / max(1e-6, b_m.makespan), 2)
    tardiness_inc = round(d_m.total_tardiness - b_m.total_tardiness, 4)

    return {
        "experiment_id": experiment_id,
        "schedule_id": schedule_id,
        "schedule_source": schedule_source,
        "interruption_policy": interruption_policy,
        "original_makespan": round(b_m.makespan, 4),
        "disrupted_makespan": round(d_m.makespan, 4),
        "makespan_increase": makespan_inc,
        "makespan_increase_pct": makespan_pct,
        "original_total_tardiness": round(b_m.total_tardiness, 4),
        "disrupted_total_tardiness": round(d_m.total_tardiness, 4),
        "tardiness_increase": tardiness_inc,
        "original_tardy_orders": b_m.tardy_orders,
        "disrupted_tardy_orders": d_m.tardy_orders,
        "newly_tardy_orders": newly_tardy_orders,
        "delayed_orders_count": delayed_orders_cnt,
        "affected_operations_count": affected_ops_cnt,
        "directly_affected_operations_count": direct_ops,
        "indirectly_affected_operations_count": indirect_ops,
        "unaffected_operations_count": len(affected_operations) - affected_ops_cnt,
        "mean_operation_delay": round(mean_op_delay, 4),
        "max_operation_delay": round(max_op_delay, 4),
        "original_mean_waiting_time": b_m.mean_waiting_time,
        "disrupted_mean_waiting_time": d_m.mean_waiting_time,
        "planned_machine_utilization_pct": b_m.average_machine_utilization_pct,
        "actual_machine_utilization_pct": d_m.average_machine_utilization_pct,
        "original_idle_time": b_m.total_idle_time,
        "disrupted_idle_time": d_m.total_idle_time,
        "total_machine_downtime": round(total_downtime, 4),
        "total_maintenance_time": round(total_maint, 4),
        "total_recovery_time": round(total_recovery, 4),
        "wasted_rework_busy_time": round(total_rework, 4),
        "original_estimated_cost_inr": b_ce["cost"],
        "disrupted_estimated_cost_inr": d_ce["cost"],
        "cost_increase_inr": round(d_ce["cost"] - b_ce["cost"], 2),
        "original_estimated_energy_kwh": b_ce["energy"],
        "disrupted_estimated_energy_kwh": d_ce["energy"],
        "energy_increase_kwh": round(d_ce["energy"] - b_ce["energy"], 4),
    }
