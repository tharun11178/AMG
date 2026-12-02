"""Dataset profiling module generating structural and statistical summaries."""

from collections import Counter
import math
import statistics
from typing import Any, Dict, List

_MISSING_TOKENS = {"", "NULL", "null", "None", "none", "NaN", "nan", "NA", "N/A"}


def _is_raw_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str):
        return val.strip() in _MISSING_TOKENS
    return False


def _try_float(val: Any) -> float | None:
    if _is_raw_missing(val) or isinstance(val, bool):
        return None
    try:
        num = float(str(val).strip())
        if math.isnan(num) or math.isinf(num):
            return None
        return num
    except (TypeError, ValueError):
        return None


def profile_datasets(
    datasets: Dict[str, List[Dict[str, Any]]],
    schemas: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Produce detailed structural and statistical profiles for all datasets."""
    profiles: Dict[str, Any] = {}

    for name, rows in datasets.items():
        schema_props = schemas.get(name, {}).get("properties", {})
        col_names = list(rows[0].keys()) if rows else list(schema_props.keys())

        row_tuples = [tuple((col, row.get(col)) for col in col_names) for row in rows]
        duplicate_rows = len(row_tuples) - len(set(row_tuples))

        column_profiles: Dict[str, Any] = {}
        for col in col_names:
            values = [row.get(col) for row in rows]
            missing_count = sum(1 for v in values if _is_raw_missing(v))
            non_missing = [v for v in values if not _is_raw_missing(v)]
            unique_count = len(set(str(v).strip() if isinstance(v, str) else v for v in non_missing))

            spec_type = schema_props.get(col, {}).get("type", "unknown")
            if isinstance(spec_type, list):
                spec_type = [t for t in spec_type if t != "null"]
                spec_type = spec_type[0] if len(spec_type) == 1 else "/".join(spec_type)

            col_summary: Dict[str, Any] = {
                "expected_type": spec_type,
                "missing_count": missing_count,
                "missing_pct": round((missing_count / len(rows) * 100.0), 2) if rows else 0.0,
                "unique_count": unique_count,
            }

            if spec_type in ("integer", "number"):
                nums = [n for n in (_try_float(v) for v in non_missing) if n is not None]
                if nums:
                    col_summary.update(
                        {
                            "min": round(min(nums), 4),
                            "max": round(max(nums), 4),
                            "mean": round(statistics.mean(nums), 4),
                            "median": round(statistics.median(nums), 4),
                            "std_dev": round(statistics.stdev(nums), 4) if len(nums) >= 2 else 0.0,
                        }
                    )
            else:
                freq = Counter(str(v).strip() for v in non_missing)
                col_summary["top_distribution"] = dict(freq.most_common(10))

            column_profiles[col] = col_summary

        profiles[name] = {
            "num_rows": len(rows),
            "num_columns": len(col_names),
            "column_names": col_names,
            "duplicate_complete_rows": duplicate_rows,
            "columns": column_profiles,
        }

    return profiles
