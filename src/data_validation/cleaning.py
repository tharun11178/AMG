"""Logically justified, fully audited data cleaning rules."""

import copy
from typing import Any, Dict, List, Tuple


def clean_datasets(
    typed_datasets: Dict[str, List[Dict[str, Any]]],
    duplicate_report: Dict[str, Any],
) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, Any]]:
    """Apply justified, non-destructive cleaning rules and log every modification.

    Rules applied:
    1. Trim residual string whitespace (logged).
    2. Recover missing optional operations.quantity / operations.batch_size from parent orders.quantity.
    3. Remove exact complete-row duplicates only (conflicting PK duplicates are NOT silently dropped).
    """
    cleaned = copy.deepcopy(typed_datasets)
    cleaning_log: List[Dict[str, Any]] = []

    # 1. Trim residual string whitespace
    for table, rows in cleaned.items():
        for idx, row in enumerate(rows):
            for col, val in list(row.items()):
                if isinstance(val, str):
                    stripped = val.strip()
                    if stripped != val:
                        cleaning_log.append(
                            {
                                "table": table,
                                "row_index": idx,
                                "column": col,
                                "original_value": val,
                                "new_value": stripped,
                                "reason": "Residual leading/trailing whitespace in string field.",
                                "cleaning_method": "STRING_WHITESPACE_TRIM",
                            }
                        )
                        row[col] = stripped

    # 2. Recover missing optional operations.quantity or batch_size from parent order
    order_qty_map = {
        str(r["order_id"]): r["quantity"]
        for r in cleaned.get("orders", [])
        if r.get("order_id") is not None and r.get("quantity") is not None
    }
    for idx, op in enumerate(cleaned.get("operations", [])):
        oid = str(op.get("order_id"))
        if oid not in order_qty_map:
            continue
        parent_qty = order_qty_map[oid]
        for field in ("quantity", "batch_size"):
            if op.get(field) is None:
                cleaning_log.append(
                    {
                        "table": "operations",
                        "row_index": idx,
                        "column": field,
                        "original_value": None,
                        "new_value": parent_qty,
                        "reason": f"Recovered missing optional '{field}' from parent order '{oid}'.",
                        "cleaning_method": "PARENT_ORDER_QUANTITY_RECOVERY",
                    }
                )
                op[field] = parent_qty

    # 3. Remove exact complete-row duplicates only (never delete conflicting PKs silently)
    exact_dups_by_table: Dict[str, set] = {}
    for dup in duplicate_report.get("duplicate_complete_rows", []):
        exact_dups_by_table.setdefault(dup["table"], set()).add(dup["duplicate_row_index"])

    for table, dup_indices in exact_dups_by_table.items():
        original_rows = cleaned.get(table, [])
        filtered_rows: List[Dict[str, Any]] = []
        for idx, row in enumerate(original_rows):
            if idx in dup_indices:
                cleaning_log.append(
                    {
                        "table": table,
                        "row_index": idx,
                        "column": "__ROW__",
                        "original_value": dict(row),
                        "new_value": None,
                        "reason": "Identical full-row duplicate removed while preserving first occurrence.",
                        "cleaning_method": "EXACT_DUPLICATE_ROW_REMOVAL",
                    }
                )
            else:
                filtered_rows.append(row)
        cleaned[table] = filtered_rows

    summary = {
        "total_cleaning_actions": len(cleaning_log),
        "actions_by_method": _count_by_method(cleaning_log),
        "cleaning_log": cleaning_log,
    }
    return cleaned, summary


def _count_by_method(logs: List[Dict[str, Any]]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for entry in logs:
        m = entry["cleaning_method"]
        counts[m] = counts.get(m, 0) + 1
    return counts
