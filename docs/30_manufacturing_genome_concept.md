# 30 — Manufacturing Genome Concept & Design Rationale

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 6 — Manufacturing Genome / Knowledge Graph  
> **Document Purpose:** Explain why AMG-DM models the factory as a connected Manufacturing Genome graph, why `nx.DiGraph` was selected, and how future phases build upon it.

---

## 1. Why the Manufacturing Genome Is Required

In Phases 4 and 5, factory data existed as **11 separate relational CSV tables** (`machines.csv`, `orders.csv`, `operations.csv`, `operation_precedence.csv`, `operation_machine_compatibility.csv`, etc.). While CSV tables are great for storage and validation, answering dynamic shop-floor questions across tables requires repeated multi-table joins:

- *If machine `M01` breaks down, which operations are directly blocked and which downstream operations in the same orders will cascade?*
- *For a delayed operation like `O001-03` (Drilling), which alternative compatible machines (`M03`) exist and which tool (`T004`) is required?*
- *Which orders and products share no dependency path with a disrupted machine and can remain untouched?*

Modeling the factory as an in-memory **Knowledge Graph** (`NetworkX`) makes these relationships explicit, traversable in milliseconds, and directly inspectable.

---

## 2. Graph Type Selected: `nx.DiGraph` vs. `nx.MultiDiGraph`

Phase 6 uses **`networkx.DiGraph`** (directed simple graph) rather than `nx.MultiDiGraph`.

### Reasoning
1. **Directional Semantics:** Manufacturing relationships have strict directionality (`Order -> CONTAINS -> Operation`, `Operation -> NEXT_OPERATION -> Operation`, `Operation -> CAN_RUN_ON -> Machine`).
2. **Unique Relationship Per Ordered Pair:** In the Phase 6 static/planning genome, every `(source_node, target_node)` pair across distinct entity types (or precedence pairs) has **at most one** relationship edge (e.g., `CONTAINS` only connects `Order -> Operation`; `CAN_RUN_ON` only connects `Operation -> Machine`).
3. **Simplicity & Compatibility:** `nx.DiGraph` avoids multi-edge key bookkeeping, works directly with `nx.is_directed_acyclic_graph`, `nx.dag_longest_path_length`, and `GraphML` serialization without complex multi-edge key translation.
4. **Future Extensibility:** If Phase 7+ introduces an assignment edge (`USES_MACHINE`) directly between `Operation` and `Machine` alongside `CAN_RUN_ON`, it can either reside on a `Schedule` node (`SCHEDULE -> Operation`), upgrade to `MultiDiGraph` if parallel `Operation -> Machine` edges are desired, or store `assigned_schedule_id` cleanly.

---

## 3. Future Applications in AMG-DM

- **Phase 7 (Basic Scheduling Engine):** Queries `NEXT_OPERATION` DAG order and `CAN_RUN_ON` compatible machines to assign valid start/end times.
- **Phase 8–12 (Simulation & GA/NSGA-II):** Encodes valid machine alternatives directly from `CAN_RUN_ON` edges and evaluates cost/power attributes stored on `Machine` nodes.
- **Phase 13–14 (Disruption Impact & Selective Rescheduling):** Traverses outward from disrupted `Machine` or `Tool` nodes along `CAN_RUN_ON` / `NEXT_OPERATION` edges to build bounded affected operation sets for *Graph-Guided Selective Rescheduling with Scope Expansion*.

---

## 4. Current Limitations (Phase 6)

1. **Pre-Scheduling State Only:** Schedule assignments (`USES_MACHINE`), dynamic `Event` nodes, and ML predictions are intentionally excluded in Phase 6 per phase boundaries.
2. **In-Memory Scale:** `NetworkX` is ideal for V1 (`60` nodes) through V3 (`~10^4` nodes); very large enterprise factories (`10^6+` nodes) would later require an external graph store.
3. **Catalog Disconnectedness:** Unused V2/V3 catalog materials (`MAT006` Stainless Steel, `MAT007` Brass) appear as isolated degree-0 nodes in V1 until products referencing them are added.
