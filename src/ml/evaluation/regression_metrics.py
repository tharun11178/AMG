"""Regression evaluation metrics (MAE, RMSE, R2)."""

import math
from typing import Dict, Sequence


def compute_regression_metrics(y_true: Sequence[float], y_pred: Sequence[float]) -> Dict[str, float]:
    """Compute MAE, RMSE, and R2 for regression predictions."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true and y_pred must have equal non-zero length.")

    n = len(y_true)
    abs_errs = [abs(float(yt) - float(yp)) for yt, yp in zip(y_true, y_pred)]
    sq_errs = [(float(yt) - float(yp)) ** 2 for yt, yp in zip(y_true, y_pred)]
    mae = sum(abs_errs) / n
    rmse = math.sqrt(sum(sq_errs) / n)

    mean_y = sum(float(yt) for yt in y_true) / n
    ss_tot = sum((float(yt) - mean_y) ** 2 for yt in y_true)
    ss_res = sum(sq_errs)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-12 else 0.0

    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
    }
