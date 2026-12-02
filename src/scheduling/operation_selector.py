"""Operation dispatching rules (FCFS, SPT, EDD, PRIORITY) for baseline scheduling."""

from typing import Any, Dict, List, Tuple


def select_next_operation(
    algorithm: str,
    ready_ops: List[str],
    operations: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
    earliest_ready_times: Dict[str, float],
    min_durations: Dict[str, float],
) -> str:
    """Select the next ready operation according to the configured dispatching rule."""
    if not ready_ops:
        raise ValueError("Cannot select next operation from an empty ready queue.")

    algo = algorithm.upper()

    def _key(op_id: str) -> Tuple[Any, ...]:
        op = operations[op_id]
        order = orders[str(op["order_id"])]
        ready_t = earliest_ready_times[op_id]
        rel_t = float(order["release_time"])
        due_t = float(order["due_time"])
        priority = int(order["priority"])
        seq = int(op["sequence_number"])
        dur = min_durations[op_id]

        if algo == "FCFS":
            # Earliest ready time, then order release time, deterministic ID tie-break
            return (ready_t, rel_t, str(op["order_id"]), seq, op_id)
        if algo == "SPT":
            # Shortest minimum estimated processing time among compatible machines
            return (dur, ready_t, str(op["order_id"]), seq, op_id)
        if algo == "EDD":
            # Earliest order due date first
            return (due_t, ready_t, str(op["order_id"]), seq, op_id)
        if algo == "PRIORITY":
            # Highest numeric priority first (5=Urgent down to 1=Low), tie-break by EDD
            return (-priority, due_t, ready_t, str(op["order_id"]), seq, op_id)
        raise ValueError(f"Unknown scheduling algorithm: {algorithm!r}")

    return min(ready_ops, key=_key)
