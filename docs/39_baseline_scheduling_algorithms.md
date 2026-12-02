# 39 — Baseline Scheduling Algorithms (Dispatching Rules)

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 7 — Basic Flexible Job Shop Scheduling Engine  
> **Document Purpose:** Document the exact sorting keys and behavior of all four baseline dispatching heuristics implemented in [`operation_selector.py`](../src/scheduling/operation_selector.py).

---

## Ready-Queue Rule

Before any dispatching rule is evaluated, `PrecedenceManager.get_ready_operations()` filters operations to **only those whose predecessors are 100% scheduled**. Unready operations are never scheduled early.

## Four Implemented Dispatching Heuristics

| Algorithm | Exact Selection Rule (`min` over ready operations) | Tie-Breaking Order | Typical Behavior |
|---|---|---|---|
| **`FCFS`** (First Come, First Served) | `(earliest_ready_time, order_release_time, order_id, sequence_number, operation_id)` | Order release time, order ID, sequence | Advances orders smoothly as they become ready without starving long jobs. |
| **`SPT`** (Shortest Processing Time) | `(min_estimated_duration, earliest_ready_time, order_id, sequence_number, operation_id)` | Ready time, order ID, sequence | Greedily runs quick steps first; can delay long finishing operations on critical paths. |
| **`EDD`** (Earliest Due Date) | `(order.due_time, earliest_ready_time, order_id, sequence_number, operation_id)` | Ready time, order ID, sequence | Focuses capacity on orders closest to their delivery deadlines (`due_time`) to reduce tardiness. |
| **`PRIORITY`** (Priority Scheduling) | `(-order.priority, order.due_time, earliest_ready_time, order_id, sequence_number, operation_id)` | EDD, ready time, order ID | Serves highest-priority orders (`5=Urgent` down to `1=Low`) first; can delay lower-priority due dates. |

> [!NOTE]
> Deterministic tie-breaking ensures every heuristic produces **100% reproducible** schedules across repeated runs.
