# 34 — Graph Validation Rules & Verification

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 6 — Manufacturing Genome / Knowledge Graph  
> **Document Purpose:** Document all structural, relational, and lossless validation checks enforced by [`graph_validator.py`](../src/manufacturing_genome/graph_validator.py).

---

## 1. Validation Categories

`validate_manufacturing_graph(graph, source_datasets)` returns a `GraphValidationReport` distinguishing:
- **Errors (`is_valid = False`):** Structural or semantic violations that break factory integrity.
- **Warnings:** Non-fatal structural observations (e.g., an operation with no `REQUIRES_TOOL` edge or an unused machine with zero capabilities).
- **Info:** Quantitative summary (`total_nodes`, `total_edges`, counts by type/relationship, `precedence_is_dag`).

The validator **never silently removes** invalid nodes or edges.

---

## 2. Enforced Validation Rules (16 Checks)

1. All 7 required node types (`Machine`, `Product`, `Order`, `Operation`, `Process`, `Material`, `Tool`) exist in the graph.
2. Every node has a valid `node_type` and unique `(node_type, entity_id)` pair.
3. Every node carries all required attributes for its entity type.
4. Every edge uses an approved relationship in `APPROVED_RELATIONSHIPS`.
5. Every edge references existing source and target nodes.
6. Every edge obeys `RELATIONSHIP_SIGNATURES` (consistent source/target `node_type` direction).
7. Every `Order` connects to at least one `Operation` via `CONTAINS`.
8. Every `Order` connects to exactly one `Product` via `PRODUCES`.
9. Every `Operation` is contained by an `Order`, requires exactly one `Process` (`REQUIRES_PROCESS`), and has at least one `CAN_RUN_ON` compatible `Machine`.
10. Every `CAN_RUN_ON` edge has `compatible == True` and `0.0 < compatibility_score <= 1.0`.
11. Every `Product` connects to exactly one `Material` via `MADE_FROM`.
12. Tool relationships (`REQUIRES_TOOL`) connect valid `Operation -> Tool` nodes.
13. Precedence edges (`NEXT_OPERATION`) stay within the same parent `order_id`.
14. The `NEXT_OPERATION` precedence subgraph is a **Directed Acyclic Graph (DAG)** with zero cycles (`nx.is_directed_acyclic_graph`).
15. When `source_datasets` are provided, node counts match every source CSV table (`0` lost records), `CAN_RUN_ON` matches `compatible == True` rows, and `NEXT_OPERATION` matches `operation_precedence.csv` row count.

---

## 3. Observed V1 Validation Result

- **`is_valid`:** `True`
- **Errors:** `0`
- **Warnings:** `0`
- **Info:** `60` nodes, `154` edges, `precedence_is_dag = True`.
