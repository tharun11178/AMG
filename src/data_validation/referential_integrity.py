"""Referential integrity (foreign-key) validation across all AMG-DM tables."""

from typing import Any, Dict, List, Set, Tuple


def _id_set(rows: List[Dict[str, Any]], col: str) -> Set[str]:
    return {str(r[col]) for r in rows if r.get(col) is not None}


def validate_referential_integrity(datasets: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """Verify all foreign-key links across master, transactional, event, and schedule tables."""
    invalid_fks: List[Dict[str, Any]] = []

    machines = _id_set(datasets.get("machines", []), "machine_id")
    materials = _id_set(datasets.get("materials", []), "material_id")
    processes = _id_set(datasets.get("processes", []), "process_id")
    tools = _id_set(datasets.get("tools", []), "tool_id")
    products = _id_set(datasets.get("products", []), "product_id")
    orders = _id_set(datasets.get("orders", []), "order_id")
    operations = _id_set(datasets.get("operations", []), "operation_id")
    schedules = _id_set(datasets.get("schedules", []), "schedule_id")
    simulations = _id_set(datasets.get("simulation_runs", []), "simulation_id")

    fk_checks: List[Tuple[str, str, Set[str], str, bool]] = [
        ("products", "material_id", materials, "materials.material_id", False),
        ("tools", "compatible_process", processes, "processes.process_id", False),
        ("orders", "product_id", products, "products.product_id", False),
        ("operations", "order_id", orders, "orders.order_id", False),
        ("operations", "process_id", processes, "processes.process_id", False),
        ("operations", "required_tool_id", tools, "tools.tool_id", True),
        ("operation_precedence", "predecessor_operation_id", operations, "operations.operation_id", False),
        ("operation_precedence", "successor_operation_id", operations, "operations.operation_id", False),
        ("operation_machine_compatibility", "operation_id", operations, "operations.operation_id", False),
        ("operation_machine_compatibility", "machine_id", machines, "machines.machine_id", False),
        ("observations", "operation_id", operations, "operations.operation_id", False),
        ("observations", "machine_id", machines, "machines.machine_id", False),
        ("observations", "process_id", processes, "processes.process_id", False),
        ("observations", "product_id", products, "products.product_id", False),
        ("observations", "material_id", materials, "materials.material_id", False),
        ("machine_events", "machine_id", machines, "machines.machine_id", True),
    ]

    # Validate optional schedule/simulation tables if present
    if "schedules" in datasets:
        fk_checks.append(("schedules", "parent_schedule_id", schedules, "schedules.schedule_id", True))
    if "schedule_operations" in datasets:
        fk_checks.extend(
            [
                ("schedule_operations", "schedule_id", schedules, "schedules.schedule_id", False),
                ("schedule_operations", "operation_id", operations, "operations.operation_id", False),
                ("schedule_operations", "machine_id", machines, "machines.machine_id", False),
            ]
        )
    if "simulation_runs" in datasets:
        fk_checks.append(("simulation_runs", "schedule_id", schedules, "schedules.schedule_id", False))
    if "experiment_results" in datasets:
        fk_checks.append(("experiment_results", "simulation_id", simulations, "simulation_runs.simulation_id", True))

    for table, col, valid_set, target, allow_null in fk_checks:
        for idx, row in enumerate(datasets.get(table, [])):
            val = row.get(col)
            if val is None:
                if not allow_null:
                    invalid_fks.append(
                        {
                            "table": table,
                            "row_index": idx,
                            "column": col,
                            "value": None,
                            "target": target,
                            "message": f"Null foreign key in non-nullable column '{col}'.",
                        }
                    )
                continue
            if str(val) not in valid_set:
                invalid_fks.append(
                    {
                        "table": table,
                        "row_index": idx,
                        "column": col,
                        "value": val,
                        "target": target,
                        "message": f"Foreign key {val!r} not found in {target}.",
                    }
                )

    return {
        "is_valid": len(invalid_fks) == 0,
        "invalid_fk_count": len(invalid_fks),
        "invalid_foreign_keys": invalid_fks,
    }
