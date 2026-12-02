"""Domain and schema numeric range validation module."""

from typing import Any, Dict, List


def _is_num(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def validate_ranges(
    datasets: Dict[str, List[Dict[str, Any]]],
    schemas: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Validate numeric bounds from Phase 3 schemas and cross-field domain rules."""
    violations: List[Dict[str, Any]] = []

    # 1. Schema min/max rules
    for name, rows in datasets.items():
        props = schemas.get(name, {}).get("properties", {})
        for row_idx, row in enumerate(rows):
            for col, spec in props.items():
                val = row.get(col)
                if val is None or not _is_num(val):
                    continue
                if "minimum" in spec and val < spec["minimum"]:
                    violations.append(
                        {
                            "table": name,
                            "row_index": row_idx,
                            "column": col,
                            "value": val,
                            "rule": f">= {spec['minimum']}",
                        }
                    )
                if "exclusiveMinimum" in spec and val <= spec["exclusiveMinimum"]:
                    violations.append(
                        {
                            "table": name,
                            "row_index": row_idx,
                            "column": col,
                            "value": val,
                            "rule": f"> {spec['exclusiveMinimum']}",
                        }
                    )
                if "maximum" in spec and val > spec["maximum"]:
                    violations.append(
                        {
                            "table": name,
                            "row_index": row_idx,
                            "column": col,
                            "value": val,
                            "rule": f"<= {spec['maximum']}",
                        }
                    )

    # 2. Cross-column & stricter Phase 3/5 domain rules
    for idx, order in enumerate(datasets.get("orders", [])):
        rel = order.get("release_time")
        due = order.get("due_time")
        if _is_num(rel) and _is_num(due) and due < rel:
            violations.append(
                {
                    "table": "orders",
                    "row_index": idx,
                    "column": "due_time",
                    "value": due,
                    "rule": f"due_time >= release_time ({rel})",
                }
            )

    for idx, obs in enumerate(datasets.get("observations", [])):
        pt = obs.get("processing_time")
        if _is_num(pt) and pt <= 0:
            violations.append(
                {
                    "table": "observations",
                    "row_index": idx,
                    "column": "processing_time",
                    "value": pt,
                    "rule": "processing_time > 0",
                }
            )

    for idx, comp in enumerate(datasets.get("operation_machine_compatibility", [])):
        compat = comp.get("compatible")
        score = comp.get("compatibility_score")
        if isinstance(compat, bool) and _is_num(score):
            if compat is False and score != 0.0:
                violations.append(
                    {
                        "table": "operation_machine_compatibility",
                        "row_index": idx,
                        "column": "compatibility_score",
                        "value": score,
                        "rule": "score must be 0.0 when compatible is False",
                    }
                )
            if compat is True and score <= 0.0:
                violations.append(
                    {
                        "table": "operation_machine_compatibility",
                        "row_index": idx,
                        "column": "compatibility_score",
                        "value": score,
                        "rule": "score must be > 0.0 when compatible is True",
                    }
                )

    for idx, sched_op in enumerate(datasets.get("schedule_operations", [])):
        st = sched_op.get("start_time")
        et = sched_op.get("end_time")
        if _is_num(st) and _is_num(et) and et < st:
            violations.append(
                {
                    "table": "schedule_operations",
                    "row_index": idx,
                    "column": "end_time",
                    "value": et,
                    "rule": f"end_time >= start_time ({st})",
                }
            )

    return {
        "is_valid": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
    }
