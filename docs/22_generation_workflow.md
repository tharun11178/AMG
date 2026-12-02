# 22 — Synthetic Data Generation Workflow

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 4 — Synthetic Dataset Generator  
> **Document Purpose:** Explain the end-to-end execution sequence of `src/data_generation/generator.py` and how to invoke it reproducibly.

---

## 1. Execution Workflow Diagram

```mermaid
flowchart TD
    A["1. Load GeneratorConfig (Preset v1/v2/v3 + random_seed)"] --> B["2. Initialize Isolated RNG: random.Random(seed)"]
    B --> C["3. Generate Master Data (machines, materials, processes, tools, products)"]
    C --> D["4. Generate Orders (orders.csv)"]
    D --> E["5. Generate Operations & Routings (operations.csv)"]
    E --> F["6. Generate Precedence DAG (operation_precedence.csv)"]
    F --> G["7. Generate FJSP Compatibility (operation_machine_compatibility.csv)"]
    G --> H["8. Generate Multi-Factor Observations (observations.csv)"]
    H --> I["9. Generate Disruption Events (machine_events.csv)"]
    I --> J["10. Run Automated Validation (8 Check Suites + JSON Schemas)"]
    J -->|"is_valid == False"| K["Halt & Raise ValueError with Exact Errors"]
    J -->|"is_valid == True"| L["11. Export 11 CSVs + dataset_manifest.json + validation_report.json"]
```

---

## 2. Step-by-Step Pipeline Execution

1. **Configuration & Seeding:** `get_preset_config("v1", random_seed=42)` creates an immutable `GeneratorConfig`. `generate_all_datasets()` initializes `rng = random.Random(config.random_seed)`.
2. **Master Data (`master_data.py`):** Generates `machines`, `materials`, `processes`, `tools`, and `products` in fixed order so downstream foreign keys (`material_id`, `compatible_process`) exist immediately.
3. **Orders (`orders.py`):** Produces `5` Phase 1 baseline orders (`O001`–`O005`) for V1, or `num_orders` seeded orders for V2/V3.
4. **Operations (`operations.py`):** Maps each order's `product_id` to its routing sequence (`4–6` steps in V1; `4–8` steps in general), assigns a matching `required_tool_id`, and generates seeded `setup_time` and `operation_complexity`.
5. **Operation Precedence (`precedence.py`):** Emits sequential edges (`allow_branching=False` in V1) or parallel diamond DAG edges (`allow_branching=True` in V2/V3).
6. **Machine Compatibility (`compatibility.py`):** Evaluates every `(operation_id, machine_id)` pair against `PROCESS_MACHINE_CAPABILITIES`, ensuring every operation has at least one `compatible=True` machine.
7. **Observations (`observations.py`):** Samples compatible `(operation, machine)` pairs across `SC001..SC{num_scenarios:03d}` and 4 operating regimes, simulating decision-time states and non-linear targets.
8. **Machine Events (`events.py`):** Generates `machine_events` prioritizing `BREAKDOWN` (~60%), plus `MAINTENANCE`, `TOOL_FAILURE`, `MATERIAL_DELAY`, and paired `REPAIR` events.
9. **Automated Validation (`validation.py`):** Validates all 11 datasets against `data/schemas/*.json` and manufacturing/DAG constraints before any file is written to disk.
10. **Export (`export.py`):** Writes schema-ordered CSV files plus `dataset_manifest.json` and `validation_report.json` into `data/synthetic/v1/`.

---

## 3. Running the Generator

From the project root:

```powershell
python -m src.data_generation.generator --version v1 --seed 42
```

To run the automated test suite:

```powershell
python -m pytest tests/data_generation -v
```
