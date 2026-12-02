"""Precedence DAG manager supporting single and multiple predecessors per operation."""

from collections import defaultdict
from typing import Any, Dict, List, Set, Tuple

import networkx as nx

from src.manufacturing_genome.graph_schema import (
    NODE_TYPE_OPERATION,
    REL_NEXT_OPERATION,
    make_node_id,
)


class PrecedenceManager:
    """Tracks predecessor/successor DAG dependencies from the Manufacturing Genome."""

    def __init__(
        self,
        operation_ids: List[str],
        precedence_edges: List[Tuple[str, str]],
    ) -> None:
        self._predecessors: Dict[str, Set[str]] = {op_id: set() for op_id in operation_ids}
        self._successors: Dict[str, Set[str]] = {op_id: set() for op_id in operation_ids}

        for pred, succ in precedence_edges:
            if pred in self._predecessors and succ in self._predecessors:
                self._predecessors[succ].add(pred)
                self._successors[pred].add(succ)

    @classmethod
    def from_genome_graph(cls, graph: nx.DiGraph) -> "PrecedenceManager":
        """Build PrecedenceManager directly from Phase 6 Manufacturing Genome DiGraph."""
        op_ids = [
            str(attrs["entity_id"])
            for _, attrs in graph.nodes(data=True)
            if attrs.get("node_type") == NODE_TYPE_OPERATION
        ]
        edges: List[Tuple[str, str]] = []
        for u, v, attrs in graph.edges(data=True):
            if attrs.get("relationship") == REL_NEXT_OPERATION:
                edges.append((str(graph.nodes[u]["entity_id"]), str(graph.nodes[v]["entity_id"])))
        return cls(op_ids, edges)

    def get_predecessors(self, operation_id: str) -> Set[str]:
        return set(self._predecessors.get(operation_id, set()))

    def get_successors(self, operation_id: str) -> Set[str]:
        return set(self._successors.get(operation_id, set()))

    def get_ready_operations(self, scheduled_end_times: Dict[str, float]) -> List[str]:
        """Return unscheduled operations whose predecessors have ALL completed."""
        ready: List[str] = []
        for op_id, preds in self._predecessors.items():
            if op_id in scheduled_end_times:
                continue
            if preds.issubset(scheduled_end_times.keys()):
                ready.append(op_id)
        return sorted(ready)

    def earliest_precedence_ready_time(
        self,
        operation_id: str,
        order_release_time: float,
        scheduled_end_times: Dict[str, float],
    ) -> float:
        """Compute max(order_release_time, max(finish of all predecessors))."""
        preds = self._predecessors.get(operation_id, set())
        if not preds:
            return float(order_release_time)
        max_pred_finish = max(scheduled_end_times[p] for p in preds)
        return float(max(order_release_time, max_pred_finish))
