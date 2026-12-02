"""Missing-value detection and semantic classification."""

from typing import Any, Dict, List

_MISSING_TOKENS = {"", "NULL", "null", "None", "none", "NaN", "nan", "NA", "N/A"}


def is_missing_value(val: Any) -> bool:
    """Return True if value represents a missing/null entry."""
    if val is None:
        return True
    if isinstance(val, str):
        return val.strip() in _MISSING_TOKENS
    return False


def detect_missing_values(
    datasets: Dict[str, List[Dict[str, Any]]],
    schemas: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Detect and classify missing values across required and optional fields."""
    findings: List[Dict[str, Any]] = []
    summary_by_table: Dict[str, Dict[str, int]] = {}
    error_count = 0

    for name, rows in datasets.items():
        schema = schemas.get(name, {})
        required_cols = set(schema.get("required", []))
        all_cols = list(rows[0].keys()) if rows else list(schema.get("properties", {}).keys())

        table_counts = {
            "required_missing_errors": 0,
            "legitimate_nulls": 0,
            "recoverable_optional": 0,
        }

        for row_idx, row in enumerate(rows):
            for col in all_cols:
                if not is_missing_value(row.get(col)):
                    continue

                if col in required_cols:
                    classification = "REQUIRED_MISSING_ERROR"
                    table_counts["required_missing_errors"] += 1
                    error_count += 1
                    note = f"Required column '{col}' is missing."
                elif name == "machine_events" and col == "machine_id":
                    evt_type = str(row.get("event_type", "")).strip()
                    if evt_type == "MATERIAL_DELAY":
                        classification = "LEGITIMATE_NULL"
                        table_counts["legitimate_nulls"] += 1
                        note = "MATERIAL_DELAY event legitimately has no single target machine_id."
                    else:
                        classification = "REQUIRED_MISSING_ERROR"
                        table_counts["required_missing_errors"] += 1
                        error_count += 1
                        note = f"Event type '{evt_type}' requires a machine_id."
                elif name == "operations" and col in ("quantity", "batch_size"):
                    classification = "OPTIONAL_MISSING_RECOVERABLE"
                    table_counts["recoverable_optional"] += 1
                    note = f"Optional '{col}' can be recovered from parent order quantity."
                else:
                    classification = "LEGITIMATE_NULL"
                    table_counts["legitimate_nulls"] += 1
                    note = f"Optional column '{col}' is allowed to be null."

                findings.append(
                    {
                        "table": name,
                        "row_index": row_idx,
                        "column": col,
                        "raw_value": row.get(col),
                        "classification": classification,
                        "note": note,
                    }
                )

        summary_by_table[name] = table_counts

    return {
        "has_required_missing_errors": error_count > 0,
        "required_missing_error_count": error_count,
        "total_missing_cells": len(findings),
        "summary_by_table": summary_by_table,
        "findings": findings,
    }
