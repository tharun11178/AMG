"""Central inspectable factory state container."""

from dataclasses import dataclass, field
from typing import Dict, List, Set

from src.simulation.event_queue import EventQueue
from src.simulation.machine_state import MachineState
from src.simulation.operation_state import OperationState
from src.simulation.order_state import OrderState
from src.simulation.simulation_clock import SimulationClock


@dataclass
class FactoryState:
    """Holds live simulated time, machine/operation/order states, precedence, and queue."""

    simulation_id: str
    schedule_id: str
    scenario_id: str
    clock: SimulationClock
    event_queue: EventQueue
    machines: Dict[str, MachineState]
    operations: Dict[str, OperationState]
    orders: Dict[str, OrderState]
    predecessors: Dict[str, Set[str]]
    successors: Dict[str, Set[str]]
    active_operations: Set[str] = field(default_factory=set)
    completed_operations: Set[str] = field(default_factory=set)
    simulation_status: str = "INITIALIZED"

    def is_all_operations_completed(self) -> bool:
        return len(self.completed_operations) == len(self.operations)

    def snapshot(self) -> Dict[str, object]:
        """Return a compact, inspectable summary of current factory state."""
        return {
            "simulation_id": self.simulation_id,
            "current_time": self.clock.current_time,
            "simulation_status": self.simulation_status,
            "active_operations": sorted(self.active_operations),
            "completed_count": len(self.completed_operations),
            "total_operations": len(self.operations),
            "queued_events": len(self.event_queue),
            "machines": {m_id: m.current_status for m_id, m in sorted(self.machines.items())},
            "orders": {o_id: o.order_status for o_id, o in sorted(self.orders.items())},
        }
