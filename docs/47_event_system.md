# 47 — Simulation Event Queue & Processing Rules

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 8 — Factory Simulation & Execution Environment  
> **Document Purpose:** Document the min-heap event queue, supported Phase 8 event types, and deterministic simultaneous-event ordering.

---

## 1. Supported Normal Execution Events (`event_queue.py`)

| Priority | Event Type | Trigger / Meaning | State Effect |
|---:|---|---|---|
| `1` | `ORDER_RELEASE` | Order reaches `release_time` | `Order`: `PENDING → RELEASED`; promotes ready operations |
| `2` | `OPERATION_COMPLETE` | Active operation reaches completion time | `Op`: `RUNNING → COMPLETED`; `Machine`: `BUSY → IDLE`; updates order progress |
| `3` | `MACHINE_IDLE` | Machine finishes releasing previous op | Logs idle state; triggers waiting ready operations assigned to this machine |
| `4` | `ORDER_COMPLETE` | Final operation of an order completes | Logs `Order`: `IN_PROGRESS → COMPLETED` |
| `5` | `OPERATION_START` | Operation reaches eligibility / planned start | Checks 5 eligibility rules; `Op`: `READY → RUNNING`; `Machine`: `IDLE → BUSY` |

## 2. Deterministic Simultaneous Event Handling

`EventQueue` uses Python's `heapq` keyed by `(simulation_time, EVENT_TYPE_PRIORITY[event_type], insertion_sequence)`.  
For example, at `t = 26.0` in `SCH001`:
1. `OPERATION_COMPLETE` (`O001-01`) finishes first (`priority = 2`),
2. `MACHINE_IDLE` (`M01`) frees the machine (`priority = 3`),
3. `OPERATION_START` (`O004-02`) sees `M01 == IDLE` and starts immediately at `t = 26.0` (`priority = 5`).

## 3. Operation Eligibility Gate (`event_processor.py`)

An operation starts if and only if **all five** conditions hold:
1. Parent order is `RELEASED` or `IN_PROGRESS`.
2. All predecessor operations are `COMPLETED` (supports multi-predecessor DAGs).
3. Assigned machine is currently `IDLE`.
4. `clock.current_time >= planned_start_time`.
5. Operation is not already `RUNNING` or `COMPLETED`.
