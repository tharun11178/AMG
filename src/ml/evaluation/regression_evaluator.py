"""Phase 10 comprehensive regression evaluator (MAE, RMSE, R2, MedAE, guarded MAPE)."""

import math
from statistics import median
from typing import Any, Dict, Sequence


def evaluate_regression(
    y_true: Sequence[float],
    y_pred: Sequence[float],
    near_zero_threshold: float = 1.0,
) -> Dict[str, Any]:
    """Compute MAE, RMSE, R2, Median Absolute Error, and near-zero-guarded MAPE."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true and y_pred must have equal non-zero length.")

    n = len(y_true)
    actuals = [float(v) for v in y_true]
    preds = [float(v) for v in y_pred]

    abs_errs = [abs(yt - yp) for yt, yp in zip(actuals, preds)]
    sq_errs = [(yt - yp) ** 2 for yt, yp in zip(actuals, preds)]

    mae = sum(abs_errs) / n
    rmse = math.sqrt(sum(sq_errs) / n)
    medae = float(median(abs_errs))

    mean_y = sum(actuals) / n
    ss_tot = sum((yt - mean_y) ** 2 for yt in actuals)
    ss_res = sum(sq_errs)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-12 else 0.0

    zero_count = sum(1 for yt in actuals if abs(yt) <= 1e-9)
    near_zero_count = sum(1 for yt in actuals if abs(yt) < near_zero_threshold)
    min_abs = min(abs(yt) for yt in actuals)

    if zero_count > 0:
        mape_pct = None
        mape_valid = False
        mape_note = f"MAPE omitted: {zero_count} target values equal zero (division by zero)."
    else:
        mape_pct = round(100.0 * sum(abs(yt - yp) / abs(yt) for yt, yp in zip(actuals, preds)) / n, 4)
        if near_zero_count > 0:
            mape_valid = False
            mape_note = (
                f"MAPE caution: {near_zero_count}/{n} values are below {near_zero_threshold} "
                f"(min={min_abs:.4f}), which inflates percentage error even for small absolute errors."
            )
        else:
            mape_valid = True
            mape_note = "MAPE valid: all actual target values are comfortably positive away from zero."

    return {
        "n": n,
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "median_ae": round(medae, 4),
        "mape_pct": mape_pct,
        "mape_valid": mape_valid,
        "mape_note": mape_note,
    }


def regression_metric_definitions() -> Dict[str, str]:
    """Human-readable metric interpretations for Phase 10 reports."""
    return {
        "mae": "Mean Absolute Error: average magnitude of error in target units; treats all deviations linearly.",
        "rmse": "Root Mean Squared Error: squares deviations before averaging, heavily penalizing occasional large outliers.",
        "r2": "Coefficient of Determination: proportion of target variance explained relative to a constant mean predictor.",
        "median_ae": "Median Absolute Error: typical (50th percentile) error magnitude robust to extreme outlier rows.",
        "mape_pct": "Mean Absolute Percentage Error: scale-free relative error; unreliable or undefined near zero.",
    }
