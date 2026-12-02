# 33 — Graph Construction, Export & Reload Pipeline

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 6 — Manufacturing Genome / Knowledge Graph  
> **Document Purpose:** Document the modular graph-building pipeline under `src/manufacturing_genome/`, export formats, and GraphML serialization handling.

---

## 1. Modular Architecture (`src/manufacturing_genome/`)

```text
src/manufacturing_genome/
├── __init__.py
├── graph_schema.py         # Node types, edge signatures, required attrs, ID prefixing
├── graph_loader.py         # Loads & type-parses cleaned data from data/processed/v1/
├── node_builder.py         # Creates Machine, Product, Order, Operation, Process, Material, Tool nodes
├── edge_builder.py         # Creates all 8 typed directed edges
├── graph_validator.py      # Validates structure, DAG acyclicity, completeness (errors/warnings/info)
├── graph_analysis.py       # Computes node/edge/degree/FJSP stats + order route traversal
├── graph_export.py         # Exports GraphML, node-link JSON, summary JSON + reload helpers
├── graph_visualization.py  # Optional static PNG (Matplotlib) with pure-Python SVG fallback
└── graph_builder.py        # End-to-end orchestrator + CLI entry point
```

---

## 2. Pipeline Execution Steps

1. **Load Cleaned Datasets (`graph_loader.py`):** Reads all 11 CSVs from `data/processed/v1/` and verifies types against `data/schemas/*.json`.
2. **Build Nodes (`node_builder.py`):** Populates `60` prefixed nodes across all 7 entity types.
3. **Build Edges (`edge_builder.py`):** Populates `154` typed edges across all 8 relationship types.
4. **Validate Graph (`graph_validator.py`):** Verifies schema conformance, DAG acyclicity, compatibility, and zero data loss against source tables.
5. **Analyze & Traverse (`graph_analysis.py`):** Computes structural/FJSP statistics and supports readable order route traversal (`get_order_route`).
6. **Export Artifacts (`graph_export.py`):** Writes to `artifacts/manufacturing_graph/`:
   - `graph.json` (lossless NetworkX node-link JSON)
   - `graph.graphml` (XML GraphML format)
   - `graph_summary.json` (validation report + graph analysis statistics)
7. **Optional Static Visualization (`graph_visualization.py`):** Generates focused order/entity-filtered static diagrams (e.g., `order_O001_route.png`).

---

## 3. GraphML Serialization Handling

`GraphML` only supports scalar primitive attributes (`bool`, `int`, `float`, `str`) and does **not** permit `None` values or nested collections. To ensure clean lossless export and reload:
- `node_builder.py` omits `None`-valued optional attributes when attaching node metadata.
- `graph_export.py` passes a GraphML-safe scalar copy (`_prepare_graphml_safe_copy`), serializing any non-scalar fields as JSON strings if ever added later.
- Both `reload_graph_from_json()` and `reload_graph_from_graphml()` were verified to reload the exact `60` nodes and `154` edges with attributes intact.

---

## 4. Running the Graph Builder

```powershell
python -m src.manufacturing_genome.graph_builder --version v1 --order O001
```
