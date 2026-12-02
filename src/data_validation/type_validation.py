"""Data type, pattern, and enum validation with logged safe parsing."""

import math
import re
from typing import Any, Dict, List, Tuple

from src.data_validation.missing_values import is_missing_value

_BOOL_TRUE = {"true", "1", "yes"}
_BOOL_FALSE = {"false", "0", "no"}


def _parse_typed_value(
    raw_val: Any,
    allowed_types: List[str],
) -> Tuple[bool, Any, bool]:
    """Parse raw string/scalar into target schema type.

    Returns:
        (success, parsed_value, was_converted)
    """
    if is_missing_value(raw_val):
        if "null" in allowed_types:
            return True, None, raw_val is not None
        return False, raw_val, False

    if "boolean" in allowed_types:
        if isinstance(raw_val, bool):
            return True, raw_val, False
        if isinstance(raw_val, str):
            norm = raw_val.strip().lower()
            if norm in _BOOL_TRUE:
                return True, True, True
            if norm in _BOOL_FALSE:
                return True, False, True
        return False, raw_val, False

    if "integer" in allowed_types:
        if isinstance(raw_val, int) and not isinstance(raw_val, bool):
            return True, raw_val, False
        if isinstance(raw_val, str):
            stripped = raw_val.strip()
            if re.match(r"^-?[0-9]+$", stripped):
                return True, int(stripped), True
        return False, raw_val, False

    if "number" in allowed_types:
        if isinstance(raw_val, (int, float)) and not isinstance(raw_val, bool):
            val = float(raw_val)
            return (not math.isnan(val) and not math.isinf(val)), val, isinstance(raw_val, int)
        if isinstance(raw_val, str):
            stripped = raw_val.strip()
            try:
                val = float(stripped)
                if math.isnan(val) or math.isinf(val):
                    return False, raw_val, False
                return True, val, True
            except ValueError:
                return False, raw_val, False

    if "string" in allowed_types:
        if isinstance(raw_val, str):
            trimmed = raw_val.strip()
            return True, trimmed, trimmed != raw_val
        return False, raw_val, False

    return False, raw_val, False


def validate_types(
    raw_datasets: Dict[str, List[Dict[str, Any]]],
    schemas: Dict[str, Dict[str, Any]],
) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, Any]]:
    """Validate types, enums, and regex patterns against Phase 3 JSON Schemas."""
    typed_datasets: Dict[str, List[Dict[str, Any]]] = {}
    type_errors: List[Dict[str, Any]] = []
    conversion_logs: List[Dict[str, Any]] = []

    for name, rows in raw_datasets.items():
        schema = schemas.get(name, {})
        properties = schema.get("properties", {})
        required = set(schema.get("required", []))

        typed_rows: List[Dict[str, Any]] = []
        for row_idx, row in enumerate(rows):
            typed_row: Dict[str, Any] = {}
            for col, val in row.items():
                spec = properties.get(col)
                if spec is None:
                    typed_row[col] = val
                    continue

                expected = spec.get("type")
                allowed = list(expected) if isinstance(expected, list) else [expected]
                if col not in required and "null" not in allowed:
                    allowed.append("null")

                ok, parsed, converted = _parse_typed_value(val, allowed)
                if not ok:
                    type_errors.append(
                        {
                            "table": name,
                            "row_index": row_idx,
                            "column": col,
                            "raw_value": val,
                            "expected_types": allowed,
                            "message": f"Invalid value {val!r} for expected type(s) {allowed}.",
                        }
                    )
                    typed_row[col] = val
                    continue

                if converted and isinstance(val, str) and val != str(parsed) and val.strip() != val:
                    conversion_logs.append(
                        {
                            "table": name,
                            "row_index": row_idx,
                            "column": col,
                            "raw_value": val,
                            "parsed_value": parsed,
                            "reason": "Whitespace trimmed or canonical type parsed from CSV text.",
                        }
                    )

                if parsed is not None:
                    if "enum" in spec and parsed not in spec["enum"]:
                        type_errors.append(
                            {
                                "table": name,
                                "row_index": row_idx,
                                "column": col,
                                "raw_value": val,
                                "expected_enum": spec["enum"],
                                "message": f"Value {parsed!r} is not in allowed categories {spec['enum']}.",
                            }
                        )
                    if "pattern" in spec and isinstance(parsed, str):
                        if not re.match(spec["pattern"], parsed):
                            type_errors.append(
                                {
                                    "table": name,
                                    "row_index": row_idx,
                                    "column": col,
                                    "raw_value": val,
                                    "expected_pattern": spec["pattern"],
                                    "message": f"Value {parsed!r} failed ID/format pattern {spec['pattern']}.",
                                }
                            )

                typed_row[col] = parsed
            typed_rows.append(typed_row)

        typed_datasets[name] = typed_rows

    report = {
        "is_valid": len(type_errors) == 0,
        "error_count": len(type_errors),
        "errors": type_errors,
        "whitespace_or_format_normalizations": len(conversion_logs),
        "conversion_logs": conversion_logs,
    }
    return typed_datasets, report
