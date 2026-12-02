"""Subgroup error analysis across manufacturing categories with small-sample guards."""

from collections import defaultdict
from typing import Any, Dict, List, Sequence


def _bin_quantity(val: Any) -> str:
    q = int(val or 0)
    if q <= 10:
        return "low (<=10)"
    if q <= 25:
        return "medium (11-25)"
    return "high (>25)"


def _bin_batch_size(val: Any) -> str:
    b = int(val or 0)
    if b <= 10:
        return "small (<=10)"
    if b <= 25:
        return "medium (11-25)"
    return "large (>25)"


def _bin_workload(val: Any) -> str:
    w = float(val or 0.0)
    if w < 0.40:
        return "low (<0.40)"
    if w < 0.70:
        return "moderate (0.40-0.69)"
    return "high (>=0.70)"


def analyze_errors_by_category(
    eval_rows: List[Dict[str, Any]],
    y_true: Sequence[float | int],
    y_pred: Sequence[float | int],
    task_type: str,
    min_reliable_n: int = 5,
) -> Dict[str, Any]:
    """Slice model errors across factory categories, marking subgroups with n < min_reliable_n."""
    if len(eval_rows) != len(y_true) or len(y_true) != len(y_pred) or not eval_rows:
        raise ValueError("eval_rows, y_true, and y_pred must have equal non-zero length.")

    dimensions = {
        "machine_type": lambda r: str(r.get("machine_type", "UNKNOWN")),
        "process_id": lambda r: str(r.get("process_id", "UNKNOWN")),
        "process_category": lambda r: str(r.get("process_category", "UNKNOWN")),
        "product_complexity": lambda r: str(r.get("product_complexity", "UNKNOWN")),
        "material_type": lambda r: str(r.get("material_type", "UNKNOWN")),
        "operation_complexity": lambda r: str(r.get("operation_complexity", "UNKNOWN")),
        "quantity_range": lambda r: _bin_quantity(r.get("quantity")),
        "batch_size_range": lambda r: _bin_batch_size(r.get("batch_size")),
        "machine_workload_tier": lambda r: _bin_workload(r.get("machine_workload")),
        "scenario_id": lambda r: str(r.get("scenario_id", "UNKNOWN")),
    }

    analysis: Dict[str, Any] = {}
    for dim_name, extractor in dimensions.items():
        buckets: Dict[str, List[int]] = defaultdict(list)
        for idx, row in enumerate(eval_rows):
            buckets[extractor(row)].append(idx)

        subgroups: Dict[str, Any] = {}
        for grp_val, indices in sorted(buckets.items()):
            n = len(indices)
            reliable = n >= min_reliable_n
            if task_type == "regression":
                errs = [float(y_true[i]) - float(y_pred[i]) for i in indices]
                abs_errs = [abs(e) for e in errs]
                subgroups[grp_val] = {
                    "n": n,
                    "reliable": reliable,
                    "mae": round(sum(abs_errs) / n, 4),
                    "mean_bias": round(sum(errs) / n, 4),
                    "note": None if reliable else f"Small sample (n={n} < {min_reliable_n}); treat as exploratory only.",
                }
            else:
                tp = sum(1 for i in indices if int(y_true[i]) == 1 and int(y_pred[i]) == 1)
                fn = sum(1 for i in indices if int(y_true[i]) == 1 and int(y_pred[i]) == 0)
                fp = sum(1 for i in indices if int(y_true[i]) == 0 and int(y_pred[i]) == 1)
                tn = sum(1 for i in indices if int(y_true[i]) == 0 and int(y_pred[i]) == 0)
                subgroups[grp_val] = {
                    "n": n,
                    "reliable": reliable,
                    "accuracy": round((tp + tn) / n, 4),
                    "positives": tp + fn,
                    "tp": tp,
                    "fp": fp,
                    "fn": fn,
                    "tn": tn,
                    "note": None if reliable else f"Small sample (n={n} < {min_reliable_n}); unreliable subgroup rate.",
                }
        analysis[dim_name] = subgroups

    return analysis
