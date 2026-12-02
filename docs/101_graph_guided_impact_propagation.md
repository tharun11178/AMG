# 101 — Graph-Guided Impact Propagation Method

## 1. Genome Entities & Edges Traversed
Using Phase 6 `artifacts/manufacturing_graph/graph.json` (`nx.DiGraph`):
- **`REL_NEXT_OPERATION`**: Directed operation precedence links (`OP_A -> OP_B`) within each order.
- **`REL_CAN_RUN_ON`**: Operation-to-machine compatibility links carrying `compatibility_score` and `capability_level`.
- **`REL_CONTAINS`**: Order-to-operation containment ordered by `sequence_number`.

## 2. Propagation Algorithm (`graph_impact_analyzer.py`)
1. **Direct Event Mapping**:
   - Machine outages (`MACHINE_BREAKDOWN`, `MACHINE_DOWNTIME`, `MAINTENANCE`) mark scheduled operations on `machine_id` whose `[start, end]` overlaps `[event_start_time, recovery_time]` (respecting `NON_PREEMPTIVE` mid-flight continuation).
   - `PROCESSING_DELAY` directly marks its target `operation_id` if unfinished or delayed past `t_resched`.
2. **Same-Machine Queue Propagation**:
   - Operations queued on the disrupted machine after a pushed slot that collide with the shifted completion window are flagged as `SAME_MACHINE_QUEUE_PUSHED`.
3. **Genome Precedence BFS (`get_downstream_operations`)**:
   - Breadth-first traversal along outgoing `REL_NEXT_OPERATION` edges records shortest hop distance (`graph_impact_hops`) and propagating root event IDs (`triggering_events`).
4. **Isolation Outcome**:
   - Operations untouched by direct outages, queue pushes, or Genome precedence are isolated as `unaffected_ops`.
