"""Scheduling performance metrics calculation (makespan, tardiness, utilization, cost, energy)."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import Any, Dict, List

from src.scheduling.schedule_builder import BuiltSchedule
from src.scheduling.schedule_validator import ScheduleValidationReport


@dataclass
class ScheduleMetrics:
    """Complete KPI summary for a validated schedule."""

    schedule_id: str
    scenario_id: str
    algorithm: str
    machine_strategy: str
    feasibility: bool
    makespan: float
    total_completion_time: float
    total_tardiness: float
    tardy_orders: int
    on_time_orders: int
    machine_utilization_pct: float
    total_idle_time: float
    total_cost: float
    total_energy: float
    runtime_seconds: float
    fallback_count: int
    per_machine_utilization: Dict[str, float]
    per_machine_idle_time: Dict[str, float]

    def to_flat_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload.pop("per_machine_utilization", None)
        payload.pop("per_machine_idle_time", None)
        return payload

    def to_schedules_schema_dict(self, schedule_version: int) -> Dict[str, Any]:
        """Return exact 12-column row matching Phase 3 schedules_schema.json."""
        return {
            "schedule_id": self.schedule_id,
            "parent_schedule_id": None,
            "scenario_id": self.scenario_id,
            "algorithm": self.algorithm,
            "schedule_stage": "BASELINE",
            "schedule_version": schedule_version,
            "creation_time": 0.0,
            "makespan": self.makespan,
            "total_tardiness": self.total_tardiness,
            "total_cost": self.total_cost,
            "total_energy": self.total_energy,
            "feasibility": self.feasibility,
        }


def compute_schedule_metrics(
    built: BuiltSchedule,
    validation_report: ScheduleValidationReport,
    machines: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
) -> ScheduleMetrics:
    """Calculate all Phase 7 scheduling metrics using exact Phase 1/3 unit definitions."""
    ops = built.operations
    makespan = round(max((op.end_time for op in ops), default=0.0), 2)

    # Order completion times, tardiness, tardy/on-time counts
    order_completions: Dict[str, float] = defaultdict(float)
    for op in ops:
        if op.end_time > order_completions[op.order_id]:
            order_completions[op.order_id] = op.end_time

    total_completion_time = 0.0
    total_tardiness = 0.0
    tardy_orders = 0
    on_time_orders = 0

    for order_id, order in orders.items():
        comp = order_completions.get(order_id, 0.0)
        due = float(order["due_time"])
        tardiness = max(0.0, comp - due)
        total_completion_time += comp
        total_tardiness += tardiness
        if tardiness > 1e-5:
            tardy_orders += 1
        else:
            on_time_orders += 1

    # Machine busy time, utilization (denominator = makespan per machine), idle time, cost, energy
    machine_busy: Dict[str, float] = {m_id: 0.0 for m_id in machines}
    total_cost = 0.0
    total_energy = 0.0

    for op in ops:
        machine_busy[op.machine_id] = machine_busy.get(op.machine_id, 0.0) + op.processing_time
        m_info = machines[op.machine_id]
        total_cost += float(m_info["hourly_cost"]) * (op.processing_time / 60.0)
        total_energy += float(m_info["power_kw"]) * (op.processing_time / 60.0)

    per_machine_util: Dict[str, float] = {}
    per_machine_idle: Dict[str, float] = {}
    total_busy = 0.0
    total_idle = 0.0
    num_machines = max(1, len(machines))

    for m_id in sorted(machines):
        busy = machine_busy[m_id]
        idle = max(0.0, makespan - busy)
        util = (busy / makespan * 100.0) if makespan > 0 else 0.0
        per_machine_util[m_id] = round(util, 2)
        per_machine_idle[m_id] = round(idle, 2)
        total_busy += busy
        total_idle += idle

    avg_util = (total_busy / (num_machines * makespan) * 100.0) if makespan > 0 else 0.0

    return ScheduleMetrics(
        schedule_id=built.schedule_id,
        scenario_id=built.scenario_id,
        algorithm=built.algorithm,
        machine_strategy=built.machine_strategy,
        feasibility=bool(validation_report.is_feasible),
        makespan=round(makespan, 2),
        total_completion_time=round(total_completion_time, 2),
        total_tardiness=round(total_tardiness, 2),
        tardy_orders=tardy_orders,
        on_time_orders=on_time_orders,
        machine_utilization_pct=round(avg_util, 2),
        total_idle_time=round(total_idle, 2),
        total_cost=round(total_cost, 2),
        total_energy=round(total_energy, 3),
        runtime_seconds=built.runtime_seconds,
        fallback_count=built.fallback_count,
        per_machine_utilization=per_machine_util,
        per_machine_idle_time=per_machine_idle,
    )
