"""Automated dataset validation against Phase 3 schemas and manufacturing constraints."""

from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Set, Tuple

from src.data_generation.compatibility import PROCESS_MACHINE_CAPABILITIES
from src.data_generation.config import GeneratorConfig

DATASET_TO_SCHEMA_FILE: Dict[str, str] = {
    "machines": "machines_schema.json",
    "products": "products_schema.json",
    "processes": "processes_schema.json",
    "materials": "materials_schema.json",
    "tools": "tools_schema.json",
    "orders": "orders_schema.json",
    "operations": "operations_schema.json",
    "operation_precedence": "operation_precedence_schema.json",
    "operation_machine_compatibility": "operation_machine_compatibility_schema.json",
    "observations": "observations_schema.json",
    "machine_events": "machine_events_schema.json",
}


@dataclass
class ValidationReport:
    """Structured result of automated synthetic dataset validation."""

    is_valid: bool
    checks_run: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    row_counts: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _validate_against_json_schema(
    name: str,
    rows: List[Dict[str, Any]],
    schema_path: Path,
    errors: List[str],
) -> None:
    """Validate row dicts against Phase 3 JSON Schema definitions."""
    if not schema_path.exists():
        errors.append(f"[{name}] Missing schema file: {schema_path}")
        return

    with schema_path.open("r", encoding="utf-8") as handle:
        schema = json.load(handle)

    properties: Dict[str, Dict[str, Any]] = schema.get("properties", {})
    required_cols: List[str] = schema.get("required", [])

    if not rows:
        if name != "machine_events":
            errors.append(f"[{name}] Dataset has 0 rows.")
        return

    columns = set(rows[0].keys())
    for col in required_cols:
        if col not in columns:
            errors.append(f"[{name}] Missing required column: {col}")

    extra_cols = [col for col in columns if col not in properties]
    if extra_cols and schema.get("additionalProperties") is False:
        errors.append(f"[{name}] Unexpected columns not in schema: {extra_cols}")

    if any(col not in columns for col in required_cols):
        return

    for row_idx, row in enumerate(rows):
        for col, spec in properties.items():
            val = row.get(col)
            if val is None or val == "":
                if col in required_cols:
                    errors.append(f"[{name}] Row {row_idx}: required column '{col}' is missing.")
                continue

            expected_types = spec.get("type")
            allowed_types = expected_types if isinstance(expected_types, list) else [expected_types]

            type_ok = False
            if "boolean" in allowed_types and isinstance(val, bool):
                type_ok = True
            elif "integer" in allowed_types and isinstance(val, int) and not isinstance(val, bool):
                type_ok = True
            elif "number" in allowed_types and isinstance(val, (int, float)) and not isinstance(val, bool):
                type_ok = True
            elif "string" in allowed_types and isinstance(val, str):
                type_ok = True

            if not type_ok:
                errors.append(f"[{name}] Row {row_idx} '{col}': invalid type {type(val).__name__} ({val!r}).")
                continue

            if "pattern" in spec and isinstance(val, str):
                if not re.match(spec["pattern"], val):
                    errors.append(f"[{name}] Row {row_idx} '{col}': {val!r} failed pattern {spec['pattern']}.")
            if "enum" in spec and val not in spec["enum"]:
                errors.append(f"[{name}] Row {row_idx} '{col}': {val!r} not in enum {spec['enum']}.")
            if "minimum" in spec and isinstance(val, (int, float)) and val < spec["minimum"]:
                errors.append(f"[{name}] Row {row_idx} '{col}': {val} < minimum {spec['minimum']}.")
            if "exclusiveMinimum" in spec and isinstance(val, (int, float)) and val <= spec["exclusiveMinimum"]:
                errors.append(f"[{name}] Row {row_idx} '{col}': {val} <= exclusiveMinimum {spec['exclusiveMinimum']}.")
            if "maximum" in spec and isinstance(val, (int, float)) and val > spec["maximum"]:
                errors.append(f"[{name}] Row {row_idx} '{col}': {val} > maximum {spec['maximum']}.")


def _has_cycle_dag(
    operations: List[Dict[str, Any]],
    precedence: List[Dict[str, Any]],
) -> bool:
    """Return True if the operation precedence graph contains a cycle (Kahn's algorithm)."""
    nodes: Set[str] = {str(op["operation_id"]) for op in operations}
    adj: Dict[str, List[str]] = defaultdict(list)
    in_degree: Dict[str, int] = {node: 0 for node in nodes}

    for edge in precedence:
        pred = str(edge["predecessor_operation_id"])
        succ = str(edge["successor_operation_id"])
        if pred not in nodes or succ not in nodes:
            continue
        adj[pred].append(succ)
        in_degree[succ] += 1

    queue = deque([n for n, deg in in_degree.items() if deg == 0])
    visited = 0
    while queue:
        curr = queue.popleft()
        visited += 1
        for nxt in adj[curr]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    return visited != len(nodes)


def validate_datasets(
    datasets: Dict[str, List[Dict[str, Any]]],
    config: GeneratorConfig,
) -> ValidationReport:
    """Run schema, primary/foreign key, manufacturing, DAG, and ML target checks."""
    errors: List[str] = []
    warnings: List[str] = []
    checks_run: List[str] = []
    row_counts = {name: len(rows) for name, rows in datasets.items()}

    # 1. JSON Schema conformance for all 11 datasets
    checks_run.append("json_schema_conformance")
    for name, schema_file in DATASET_TO_SCHEMA_FILE.items():
        if name not in datasets:
            errors.append(f"Missing required dataset: {name}")
            continue
        _validate_against_json_schema(name, datasets[name], config.schema_dir / schema_file, errors)

    if errors:
        return ValidationReport(is_valid=False, checks_run=checks_run, errors=errors, warnings=warnings, row_counts=row_counts)

    machines = datasets["machines"]
    materials = datasets["materials"]
    processes = datasets["processes"]
    tools = datasets["tools"]
    products = datasets["products"]
    orders = datasets["orders"]
    operations = datasets["operations"]
    precedence = datasets["operation_precedence"]
    compatibility = datasets["operation_machine_compatibility"]
    observations = datasets["observations"]
    events = datasets["machine_events"]

    # 2. Unique primary keys
    checks_run.append("unique_primary_keys")
    pk_map: Dict[str, List[str]] = {
        "machines": ["machine_id"],
        "materials": ["material_id"],
        "processes": ["process_id"],
        "tools": ["tool_id"],
        "products": ["product_id"],
        "orders": ["order_id"],
        "operations": ["operation_id"],
        "operation_precedence": ["predecessor_operation_id", "successor_operation_id"],
        "operation_machine_compatibility": ["operation_id", "machine_id"],
        "observations": ["observation_id"],
        "machine_events": ["event_id"],
    }
    for name, pk_cols in pk_map.items():
        seen: Set[Tuple[Any, ...]] = set()
        for row in datasets[name]:
            key = tuple(row.get(col) for col in pk_cols)
            if key in seen:
                errors.append(f"[{name}] Duplicate primary key detected on {pk_cols}: {key}")
                break
            seen.add(key)

    # 3. Foreign key integrity
    checks_run.append("referential_integrity")
    machine_ids = {r["machine_id"] for r in machines}
    material_ids = {r["material_id"] for r in materials}
    process_ids = {r["process_id"] for r in processes}
    tool_ids = {r["tool_id"] for r in tools}
    product_ids = {r["product_id"] for r in products}
    order_ids = {r["order_id"] for r in orders}
    operation_ids = {r["operation_id"] for r in operations}

    if not {r["material_id"] for r in products}.issubset(material_ids):
        errors.append("[products] Invalid material_id foreign key.")
    if not {r["compatible_process"] for r in tools}.issubset(process_ids):
        errors.append("[tools] Invalid compatible_process foreign key.")
    if not {r["product_id"] for r in orders}.issubset(product_ids):
        errors.append("[orders] Invalid product_id foreign key.")
    if not {r["order_id"] for r in operations}.issubset(order_ids):
        errors.append("[operations] Invalid order_id foreign key.")
    if not {r["process_id"] for r in operations}.issubset(process_ids):
        errors.append("[operations] Invalid process_id foreign key.")
    if not {r["required_tool_id"] for r in operations if r.get("required_tool_id") is not None}.issubset(tool_ids):
        errors.append("[operations] Invalid required_tool_id foreign key.")
    if not {r["predecessor_operation_id"] for r in precedence}.issubset(operation_ids):
        errors.append("[operation_precedence] Invalid predecessor_operation_id.")
    if not {r["successor_operation_id"] for r in precedence}.issubset(operation_ids):
        errors.append("[operation_precedence] Invalid successor_operation_id.")
    if not {r["operation_id"] for r in compatibility}.issubset(operation_ids):
        errors.append("[operation_machine_compatibility] Invalid operation_id.")
    if not {r["machine_id"] for r in compatibility}.issubset(machine_ids):
        errors.append("[operation_machine_compatibility] Invalid machine_id.")
    if not {r["operation_id"] for r in observations}.issubset(operation_ids):
        errors.append("[observations] Invalid operation_id.")
    if not {r["machine_id"] for r in observations}.issubset(machine_ids):
        errors.append("[observations] Invalid machine_id.")
    if not {r["process_id"] for r in observations}.issubset(process_ids):
        errors.append("[observations] Invalid process_id.")
    if not {r["product_id"] for r in observations}.issubset(product_ids):
        errors.append("[observations] Invalid product_id.")
    if not {r["material_id"] for r in observations}.issubset(material_ids):
        errors.append("[observations] Invalid material_id.")
    if not {r["machine_id"] for r in events if r.get("machine_id") is not None}.issubset(machine_ids):
        errors.append("[machine_events] Invalid machine_id foreign key.")

    # 4. Time, quantity & routing checks
    checks_run.append("manufacturing_time_quantity_and_routing")
    for order in orders:
        if float(order["due_time"]) < float(order["release_time"]):
            errors.append(f"[orders] {order['order_id']} has due_time < release_time.")
        if int(order["quantity"]) <= 0:
            errors.append(f"[orders] {order['order_id']} has quantity <= 0.")

    op_counts = Counter(r["order_id"] for r in operations)
    for oid in order_ids:
        cnt = op_counts.get(oid, 0)
        if cnt == 0:
            errors.append(f"[operations] Order {oid} has zero operations.")
        elif cnt < config.min_operations_per_order or cnt > config.max_operations_per_order:
            errors.append(
                f"[operations] Order {oid} has {cnt} ops (outside [{config.min_operations_per_order}, {config.max_operations_per_order}])."
            )

    seq_seen: Set[Tuple[str, int]] = set()
    for op in operations:
        seq_key = (str(op["order_id"]), int(op["sequence_number"]))
        if seq_key in seq_seen:
            errors.append(f"[operations] Duplicate sequence_number {seq_key}.")
        seq_seen.add(seq_key)

    # 5. Precedence DAG & self-loop checks
    checks_run.append("precedence_dag_acyclicity")
    for edge in precedence:
        if edge["predecessor_operation_id"] == edge["successor_operation_id"]:
            errors.append(f"[operation_precedence] Self-loop on {edge['predecessor_operation_id']}.")
    if _has_cycle_dag(operations, precedence):
        errors.append("[operation_precedence] Precedence graph contains a cycle.")

    # 6. Machine compatibility checks
    checks_run.append("fjsp_machine_compatibility")
    compat_true = [r for r in compatibility if r["compatible"] is True]
    ops_with_compat = {r["operation_id"] for r in compat_true}
    missing_compat = operation_ids - ops_with_compat
    if missing_compat:
        errors.append(f"[operation_machine_compatibility] Operations without compatible machine: {sorted(missing_compat)}")

    op_proc_map = {r["operation_id"]: r["process_id"] for r in operations}
    mach_type_map = {r["machine_id"]: r["machine_type"] for r in machines}
    for row in compatibility:
        if row["compatible"] is False and float(row["compatibility_score"]) > 0:
            errors.append(f"[operation_machine_compatibility] Incompatible row has score > 0: {row}")
        if row["compatible"] is True and float(row["compatibility_score"]) <= 0:
            errors.append(f"[operation_machine_compatibility] Compatible row has score <= 0: {row}")
        if row["compatible"] is True:
            proc_id = op_proc_map.get(row["operation_id"])
            m_type = mach_type_map.get(row["machine_id"])
            if (proc_id, m_type) not in PROCESS_MACHINE_CAPABILITIES:
                errors.append(
                    f"[operation_machine_compatibility] Incompatible capability: {row['operation_id']} ({proc_id}) -> {row['machine_id']} ({m_type})."
                )

    # 7. Observation targets & distribution checks
    checks_run.append("observations_targets_and_distributions")
    defect_count = 0
    for obs in observations:
        if float(obs["processing_time"]) <= 0:
            errors.append(f"[observations] {obs['observation_id']} has processing_time <= 0.")
        if float(obs["cost"]) < 0:
            errors.append(f"[observations] {obs['observation_id']} has cost < 0.")
        if float(obs["energy_kwh"]) < 0:
            errors.append(f"[observations] {obs['observation_id']} has energy_kwh < 0.")
        defect_count += int(obs["quality_label"])
    defect_rate = defect_count / max(1, len(observations))
    if defect_rate == 0.0 or defect_rate == 1.0:
        warnings.append(f"[observations] Extreme quality_label class balance: defect_rate={defect_rate:.3f}.")

    # 8. Machine events logic
    checks_run.append("machine_events_logic")
    for evt in events:
        if evt["event_type"] != "MATERIAL_DELAY" and evt.get("machine_id") is None:
            errors.append(f"[machine_events] Event {evt['event_id']} ({evt['event_type']}) missing machine_id.")

    return ValidationReport(
        is_valid=len(errors) == 0,
        checks_run=checks_run,
        errors=errors,
        warnings=warnings,
        row_counts=row_counts,
    )
