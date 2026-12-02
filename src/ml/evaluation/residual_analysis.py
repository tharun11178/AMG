"""Residual analysis (Residual = Actual - Predicted) for regression models."""

from collections import defaultdict
import math
from typing import Any, Dict, List, Optional, Sequence


def _pearson_corr(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    if len(xs) < 3 or len(xs) != len(ys):
        return None
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx < 1e-12 or dy < 1e-12:
        return 0.0
    return round(num / (dx * dy), 4)


def _quantile(sorted_vals: Sequence[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = pos - lo
    return sorted_vals[lo] + frac * (sorted_vals[hi] - sorted_vals[lo])


def analyze_regression_residuals(
    eval_rows: List[Dict[str, Any]],
    y_true: Sequence[float],
    y_pred: Sequence[float],
    target_name: str,
) -> Dict[str, Any]:
    """Compute Residual = Actual - Predicted statistics, correlations, bias, and extreme cases."""
    if len(eval_rows) != len(y_true) or len(y_true) != len(y_pred) or not eval_rows:
        raise ValueError("eval_rows, y_true, and y_pred must have equal non-zero length.")

    actuals = [float(a) for a in y_true]
    preds = [float(p) for p in y_pred]
    residuals = [a - p for a, p in zip(actuals, preds)]
    abs_errors = [abs(r) for r in residuals]
    n = len(residuals)

    res_mean = sum(residuals) / n
    res_var = sum((r - res_mean) ** 2 for r in residuals) / max(1, n - 1)
    res_std = math.sqrt(res_var)
    sorted_res = sorted(residuals)
    sorted_abs = sorted(abs_errors)

    target_scale = max(1e-6, sum(abs(a) for a in actuals) / n)
    rel_bias = abs(res_mean) / target_scale
    if rel_bias <= 0.02:
        bias_direction = "approximately_unbiased"
    elif res_mean > 0:
        bias_direction = "systematic_underprediction"
    else:
        bias_direction = "systematic_overprediction"

    corrs = {
        "predicted_value": _pearson_corr(preds, residuals),
        "setup_time": _pearson_corr([float(r.get("setup_time", 0.0) or 0.0) for r in eval_rows], residuals),
        "operation_complexity": _pearson_corr(
            [float(r.get("operation_complexity", 0.0) or 0.0) for r in eval_rows], residuals
        ),
        "quantity": _pearson_corr([float(r.get("quantity", 0.0) or 0.0) for r in eval_rows], residuals),
        "machine_workload": _pearson_corr(
            [float(r.get("machine_workload", 0.0) or 0.0) for r in eval_rows], residuals
        ),
    }

    records = []
    by_machine_type: Dict[str, List[float]] = defaultdict(list)
    by_process_id: Dict[str, List[float]] = defaultdict(list)
    by_complexity: Dict[str, List[float]] = defaultdict(list)

    for row, act, pred, res, ae in zip(eval_rows, actuals, preds, residuals, abs_errors):
        m_type = str(row.get("machine_type", "UNKNOWN"))
        p_id = str(row.get("process_id", "UNKNOWN"))
        comp = str(row.get("operation_complexity", "UNKNOWN"))
        by_machine_type[m_type].append(res)
        by_process_id[p_id].append(res)
        by_complexity[comp].append(res)
        records.append(
            {
                "observation_id": row.get("observation_id"),
                "scenario_id": row.get("scenario_id"),
                "process_id": p_id,
                "machine_type": m_type,
                "operation_complexity": row.get("operation_complexity"),
                "actual": round(act, 4),
                "predicted": round(pred, 4),
                "residual": round(res, 4),
                "abs_error": round(ae, 4),
            }
        )

    largest_errors = sorted(records, key=lambda x: -x["abs_error"])[:5]

    def _summarize_group(buckets: Dict[str, List[float]]) -> Dict[str, Dict[str, Any]]:
        return {
            key: {
                "n": len(vals),
                "mean_residual": round(sum(vals) / len(vals), 4),
                "mae": round(sum(abs(v) for v in vals) / len(vals), 4),
                "reliable": len(vals) >= 5,
            }
            for key, vals in sorted(buckets.items())
        }

    return {
        "target_name": target_name,
        "definition": "Residual = Actual - Predicted (positive = underprediction, negative = overprediction)",
        "n": n,
        "residual_mean": round(res_mean, 4),
        "residual_std": round(res_std, 4),
        "residual_variance": round(res_var, 4),
        "residual_min": round(sorted_res[0], 4),
        "residual_q25": round(_quantile(sorted_res, 0.25), 4),
        "residual_median": round(_quantile(sorted_res, 0.50), 4),
        "residual_q75": round(_quantile(sorted_res, 0.75), 4),
        "residual_max": round(sorted_res[-1], 4),
        "abs_error_p90": round(_quantile(sorted_abs, 0.90), 4),
        "bias_direction": bias_direction,
        "correlations_with_residual": corrs,
        "group_residual_summary": {
            "machine_type": _summarize_group(by_machine_type),
            "process_id": _summarize_group(by_process_id),
            "operation_complexity": _summarize_group(by_complexity),
        },
        "largest_errors": largest_errors,
        "raw_points": [
            {"actual": round(a, 4), "predicted": round(p, 4), "residual": round(r, 4)}
            for a, p, r in zip(actuals, preds, residuals)
        ],
        "caveat": "Residual patterns diagnose statistical error structure on evaluated synthetic rows; they do not prove physical or causal model correctness.",
    }
