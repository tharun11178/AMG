# 32 — Manufacturing Genome Relationships & Edge Attributes

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 6 — Manufacturing Genome / Knowledge Graph  
> **Document Purpose:** Document all 8 typed directed relationships, their directions, source datasets, and edge attributes implemented in [`edge_builder.py`](../src/manufacturing_genome/edge_builder.py).

---

## 1. Approved Relationship Types (`8` Types)

| Relationship | Direction (`Source → Target`) | Source Dataset / Origin | Edge Attributes | Meaning |
|---|---|---|---|---|
| **`CONTAINS`** | `Order → Operation` | `operations.csv` (`order_id`) | `relationship`, `source_entity`, `target_entity` | Links each customer order to its constituent operations. |
| **`PRODUCES`** | `Order → Product` | `orders.csv` (`product_id`) | `relationship`, `source_entity`, `target_entity` | Links customer demand to the target product type. |
| **`MADE_FROM`** | `Product → Material` | `products.csv` (`material_id`) | `relationship`, `source_entity`, `target_entity` | Links each product to its raw stock material. |
| **`REQUIRES_PROCESS`** | `Operation → Process` | `operations.csv` (`process_id`) | `relationship`, `source_entity`, `target_entity` | Specifies the manufacturing process needed by the operation. |
| **`REQUIRES_TOOL`** | `Operation → Tool` | `operations.csv` (`required_tool_id`) | `relationship`, `source_entity`, `target_entity` | Links an operation to its required cutting tool or gauge (when present). |
| **`NEXT_OPERATION`** | `Operation → Operation` | `operation_precedence.csv` | `relationship`, `source_entity`, `target_entity` | Acyclic precedence dependency (`predecessor -> successor`). |
| **`CAN_RUN_ON`** | `Operation → Machine` | `operation_machine_compatibility.csv` (`compatible == True`) | `relationship`, `source_entity`, `target_entity`, `compatible`, `compatibility_score`, `capability_level` | Flexible Job Shop eligibility edge linking an operation to compatible machines. |
| **`HAS_CAPABILITY`** | `Machine → Process` | `machines.csv` + `PROCESS_MACHINE_CAPABILITIES` | `relationship`, `source_entity`, `target_entity`, `capability_level` | Records which manufacturing processes each machine supports. |

---

## 2. Design Decisions on Edges

1. **Only `compatible == True` rows become `CAN_RUN_ON` edges:** Non-compatible `(operation, machine)` pairs (`compatible=False`, `score=0.0`) are intentionally omitted from `CAN_RUN_ON` edges so graph neighbors of an `Operation` directly represent *eligible* machines.
2. **Consistent Directionality:** Every edge enforces `(expected_source_type -> expected_target_type)` via `RELATIONSHIP_SIGNATURES` in `graph_schema.py` and verified by `graph_validator.py`.
3. **No Invented Attributes:** Edge attributes preserve only fields directly present in the validated datasets and capability matrix.
