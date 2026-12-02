# 31 — Manufacturing Genome Graph Schema & Node Identifier Strategy

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 6 — Manufacturing Genome / Knowledge Graph  
> **Document Purpose:** Define all 7 node types, their exact validated attributes, and the globally unique node ID naming strategy implemented in [`graph_schema.py`](../src/manufacturing_genome/graph_schema.py).

---

## 1. Node Identifier Strategy

Raw entity IDs across different tables are not guaranteed to remain globally unique forever (e.g., `P01` vs. `P001` or `1` vs. `1`). To prevent accidental node collisions in NetworkX, every node uses a **canonical prefixed identifier**:

| Entity Type (`node_type`) | Prefix Format | Example Node ID | Original `entity_id` Attribute |
|---|---|---|---|
| `Machine` | `MACHINE:{machine_id}` | `MACHINE:M01` | `M01` |
| `Product` | `PRODUCT:{product_id}` | `PRODUCT:PRD001` | `PRD001` |
| `Order` | `ORDER:{order_id}` | `ORDER:O001` | `O001` |
| `Operation` | `OPERATION:{operation_id}` | `OPERATION:O001-01` | `O001-01` |
| `Process` | `PROCESS:{process_id}` | `PROCESS:PRC001` | `PRC001` |
| `Material` | `MATERIAL:{material_id}` | `MATERIAL:MAT001` | `MAT001` |
| `Tool` | `TOOL:{tool_id}` | `TOOL:T001` | `T001` |

Every node preserves `node_type` and `entity_id` alongside its dataset attributes.

---

## 2. Node Types & Validated Attributes (V1 Clean Schema)

Only fields actually present in `data/processed/v1/` are attached as node attributes:

| Node Type | Required Attributes (`graph_validator.py`) | Additional Optional Attributes |
|---|---|---|
| **`Machine`** | `entity_id`, `machine_id`, `machine_name`, `machine_type`, `speed_factor`, `hourly_cost`, `power_kw`, `status` | `reliability`, `availability`, `machine_age` |
| **`Product`** | `entity_id`, `product_id`, `product_name`, `material_id`, `complexity` | `weight_kg`, `description` |
| **`Order`** | `entity_id`, `order_id`, `product_id`, `quantity`, `release_time`, `due_time`, `priority`, `order_status` | — |
| **`Operation`** | `entity_id`, `operation_id`, `order_id`, `process_id`, `sequence_number`, `setup_time`, `operation_complexity` | `quantity`, `required_tool_id`, `batch_size` |
| **`Process`** | `entity_id`, `process_id`, `process_name`, `process_category` | `description` |
| **`Material`** | `entity_id`, `material_id`, `material_name`, `material_type`, `hardness`, `unit_cost`, `unit` | `density` |
| **`Tool`** | `entity_id`, `tool_id`, `tool_name`, `tool_type`, `condition_score`, `compatible_process` | `remaining_life` |
