# 35 — V1 Manufacturing Genome Graph Analysis Report

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 6 — Manufacturing Genome / Knowledge Graph  
> **Document Purpose:** Present observed structural, FJSP flexibility, precedence, connectivity, and route-traversal statistics for the cleaned V1 graph (`artifacts/manufacturing_graph/graph_summary.json`).

---

## 1. Node & Edge Counts

- **Total Nodes:** `60`
- **Total Edges:** `154`

| Node Type | Count |
|---|---:|
| `Operation` | `25` |
| `Tool` | `8` |
| `Material` | `7` |
| `Process` | `6` |
| `Product` | `5` |
| `Order` | `5` |
| `Machine` | `4` |

| Relationship Type | Count |
|---|---:|
| `CAN_RUN_ON` | `40` |
| `CONTAINS` | `25` |
| `REQUIRES_PROCESS` | `25` |
| `REQUIRES_TOOL` | `25` |
| `NEXT_OPERATION` | `20` |
| `HAS_CAPABILITY` | `9` |
| `MADE_FROM` | `5` |
| `PRODUCES` | `5` |

---

## 2. Degree, Flexibility & Precedence Statistics

- **Degree Statistics:** `min_degree = 0`, `max_degree = 23`, `mean_degree = 5.133`, `mean_in_degree = 2.567`, `mean_out_degree = 2.567`.
- **FJSP Flexibility:**
  - Total operations: `25`
  - Operations with **multiple** compatible machines: **`15`** (`60.0%` flexibility ratio; e.g., Cutting `M01`/`M02`, Drilling `M01`/`M03`, Inspection `M01`/`M04`)
  - Mean compatible machines per operation: **`1.6`**
- **Machine Capability Counts:**
  - `M01` (CNC Milling): `4` processes (`Cutting`, `Drilling`, `Inspection`, `Milling` — includes provisional `Cutting`/`Inspection` backup mappings)
  - `M02` (CNC Lathe): `2` processes (`Cutting`, `Turning`)
  - `M03` (Drilling Machine): `1` process (`Drilling`)
  - `M04` (Grinding Machine): `2` processes (`Grinding`, `Inspection`)
- **Route & Precedence Statistics:**
  - Orders: `5` (`min = 4` ops, `max = 6` ops, `mean = 5.0` ops)
  - Precedence edges: `20`, `is_dag = True`, longest dependency chain = `6` operations (`PRD003` Gear and `PRD005` Housing)
- **Connectivity Interpretation:**
  - `weakly_connected_components = 3` (`undirected_connected_components = 3`).
  - **Why 3 components instead of 1?** Five V1 products (`PRD001`–`PRD005`) use `MAT001`–`MAT005`, leaving `MAT006` (Stainless Steel) and `MAT007` (Brass) in `materials.csv` as two unused catalog nodes (`degree = 0`) alongside the single connected factory component of `58` active nodes!

---

## 3. Observed Order Route Traversal Examples (`O001`–`O005`)

- **`O001` (Shaft ×20, Carbon Steel):** `Cutting → Turning → Drilling → Grinding → Inspection`
  - `O001-01` (Cutting, `T001`): `M02 (0.78)`, `M01 (0.71)`
  - `O001-02` (Turning, `T002`): `M02 (0.96)`
  - `O001-03` (Drilling, `T004`): `M03 (0.96)`, `M01 (0.78)`
  - `O001-04` (Grinding, `T006`): `M04 (0.97)`
  - `O001-05` (Inspection, `T007`): `M01 (0.74)`, `M04 (0.73)`
- **`O002` (Bracket ×15, Aluminum):** `Cutting → Milling → Drilling → Inspection`
- **`O003` (Gear ×10, Alloy Steel):** `Cutting → Turning → Drilling → Milling → Grinding → Inspection`
- **`O004` (Plate ×25, Mild Steel):** `Cutting → Milling → Drilling → Inspection`
- **`O005` (Housing ×12, Cast Iron):** `Cutting → Milling → Turning → Drilling → Grinding → Inspection`
