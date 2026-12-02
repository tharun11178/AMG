"""Simulation execution metrics calculator."""

from dataclasses import asdict, dataclass
import statistics
from typing import Any, Dict, List

from src.simulation.factory_state import FactoryState


@dataclass
class SimulationMetrics:
    """Comprehensive execution metrics derived from simulated FactoryState."""

    simulation_id: str
    schedule_id: str
    scenario_id: str
    algorithm: str
    makespan: float
    simulation_duration: float
    operations_executed: int
    orders_completed: int
    throughput: int
    total_tardiness: float
    tardy_orders: int
    on_time_orders: int
    average_machine_utilization_pct: float
    total_busy_time: float
    total_idle_time: float
    mean_waiting_time: float
    max_waiting_time: float
    mean_start_deviation: float
    mean_completion_deviation: float
    per_machine_busy_time: Dict[str, float]
    per_machine_idle_time: Dict[str, float]
    per_machine_utilization_pct: Dict[str, float]

    def to_flat_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload.pop("per_machine_busy_time", None)
        payload.pop("per_machine_idle_time", None)
        payload.pop("per_machine_utilization_pct", None)
        return payload


def compute_simulation_metrics(
    state: FactoryState,
    algorithm: str,
    execution_records: List[Dict[str, Any]],
) -> SimulationMetrics:
    """Calculate simulation KPIs with horizon = simulated makespan."""
    actual_ends = [
        float(op.actual_end_time)
        for op in state.operations.values()
        if op.actual_end_time is not None
    ]
    makespan = round(max(actual_ends, default=0.0), 4)

    # Order completions, tardiness, throughput
    total_tardiness = 0.0
    tardy_orders = 0
    on_time_orders = 0
    orders_completed = 0

    for order in state.orders.values():
        if order.order_status == "COMPLETED" and order.order_completion_time is not None:
            orders_completed += 1
            tardiness = max(0.0, float(order.order_completion_time) - float(order.due_time))
            total_tardiness += tardiness
            if tardiness > 1e-5:
                tardy_orders += 1
            else:
                on_time_orders += 1

    # Machine busy/idle & utilization (denominator = makespan per machine)
    per_busy: Dict[str, float] = {}
    per_idle: Dict[str, float] = {}
    per_util: Dict[str, float] = {}
    total_busy = 0.0
    total_idle = 0.0
    num_machines = max(1, len(state.machines))

    for m_id in sorted(state.machines):
        m_state = state.machines[m_id]
        busy = round(m_state.accumulated_busy_time, 4)
        idle = round(m_state.accumulated_idle_time, 4)
        util = round((busy / makespan * 100.0), 2) if makespan > 0 else 0.0
        per_busy[m_id] = busy
        per_idle[m_id] = idle
        per_util[m_id] = util
        total_busy += busy
        total_idle += idle

    avg_util = round((total_busy / (num_machines * makespan) * 100.0), 2) if makespan > 0 else 0.0

    waiting_times = [float(r["waiting_time"]) for r in execution_records]
    start_devs = [abs(float(r["start_deviation"])) for r in execution_records if r["start_deviation"] is not None]
    end_devs = [abs(float(r["completion_deviation"])) for r in execution_records if r["completion_deviation"] is not None]

    return SimulationMetrics(
        simulation_id=state.simulation_id,
        schedule_id=state.schedule_id,
        scenario_id=state.scenario_id,
        algorithm=algorithm,
        makespan=round(makespan, 2),
        simulation_duration=round(state.clock.current_time, 2),
        operations_executed=len(state.completed_operations),
        orders_completed=orders_completed,
        throughput=orders_completed,
        total_tardiness=round(total_tardiness, 2),
        tardy_orders=tardy_orders,
        on_time_orders=on_time_orders,
        average_machine_utilization_pct=avg_util,
        total_busy_time=round(total_busy, 2),
        total_idle_time=round(total_idle, 2),
        mean_waiting_time=round(statistics.mean(waiting_times), 2) if waiting_times else 0.0,
        max_waiting_time=round(max(waiting_times), 2) if waiting_times else 0.0,
        mean_start_deviation=round(statistics.mean(start_devs), 4) if start_devs else 0.0,
        mean_completion_deviation=round(statistics.mean(end_devs), 4) if end_devs else 0.0,
        per_machine_busy_time=per_busy,
        per_machine_idle_time=per_idle,
        per_machine_utilization_pct=per_util,
    )
