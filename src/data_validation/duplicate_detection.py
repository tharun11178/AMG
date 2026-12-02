"""Duplicate detection across primary keys, rows, observations, and relationships."""

from typing import Any, Dict, List, Set, Tuple

PRIMARY_KEYS: Dict[str, List[str]] = {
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
    "schedules": ["schedule_id"],
    "schedule_operations": ["schedule_id", "operation_id"],
    "simulation_runs": ["simulation_id"],
    "experiment_results": ["experiment_id"],
}


def _norm(val: Any) -> Any:
    return val.strip() if isinstance(val, str) else val


def detect_duplicates(datasets: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """Detect duplicate PKs, exact full rows, duplicate observations, and duplicate relationships."""
    duplicate_pks: List[Dict[str, Any]] = []
    duplicate_rows: List[Dict[str, Any]] = []
    duplicate_observations: List[Dict[str, Any]] = []
    duplicate_relationships: List[Dict[str, Any]] = []

    for name, rows in datasets.items():
        if not rows:
            continue
        cols = list(rows[0].keys())

        # 1. Exact duplicate complete rows
        seen_rows: Dict[Tuple[Any, ...], int] = {}
        for idx, row in enumerate(rows):
            sig = tuple(_norm(row.get(c)) for c in cols)
            if sig in seen_rows:
                duplicate_rows.append(
                    {"table": name, "first_row_index": seen_rows[sig], "duplicate_row_index": idx}
                )
            else:
                seen_rows[sig] = idx

        # 2. Duplicate primary keys
        pk_cols = PRIMARY_KEYS.get(name, [])
        if pk_cols:
            seen_pks: Dict[Tuple[Any, ...], int] = {}
            for idx, row in enumerate(rows):
                pk_val = tuple(_norm(row.get(c)) for c in pk_cols)
                if pk_val in seen_pks:
                    duplicate_pks.append(
                        {
                            "table": name,
                            "pk_columns": pk_cols,
                            "pk_value": list(pk_val),
                            "first_row_index": seen_pks[pk_val],
                            "duplicate_row_index": idx,
                        }
                    )
                else:
                    seen_pks[pk_val] = idx

    # 3. Duplicate relationship checks (e.g., duplicate sequence_number within order)
    if "operations" in datasets:
        seen_seq: Dict[Tuple[Any, Any], int] = {}
        for idx, row in enumerate(datasets["operations"]):
            rel_key = (_norm(row.get("order_id")), _norm(row.get("sequence_number")))
            if rel_key in seen_seq:
                duplicate_relationships.append(
                    {
                        "table": "operations",
                        "relationship": "(order_id, sequence_number)",
                        "key": list(rel_key),
                        "first_row_index": seen_seq[rel_key],
                        "duplicate_row_index": idx,
                    }
                )
            else:
                seen_seq[rel_key] = idx

    # 4. Duplicate semantic observations (identical feature+target state ignoring observation_id)
    if "observations" in datasets and datasets["observations"]:
        obs_rows = datasets["observations"]
        obs_cols = [c for c in obs_rows[0].keys() if c != "observation_id"]
        seen_obs: Dict[Tuple[Any, ...], int] = {}
        for idx, row in enumerate(obs_rows):
            sig = tuple(_norm(row.get(c)) for c in obs_cols)
            if sig in seen_obs:
                duplicate_observations.append(
                    {
                        "first_observation_id": obs_rows[seen_obs[sig]].get("observation_id"),
                        "duplicate_observation_id": row.get("observation_id"),
                        "first_row_index": seen_obs[sig],
                        "duplicate_row_index": idx,
                    }
                )
            else:
                seen_obs[sig] = idx

    total_issues = (
        len(duplicate_pks)
        + len(duplicate_rows)
        + len(duplicate_observations)
        + len(duplicate_relationships)
    )
    return {
        "has_duplicates": total_issues > 0,
        "total_duplicate_issues": total_issues,
        "duplicate_primary_keys": duplicate_pks,
        "duplicate_complete_rows": duplicate_rows,
        "duplicate_observations": duplicate_observations,
        "duplicate_relationships": duplicate_relationships,
    }
