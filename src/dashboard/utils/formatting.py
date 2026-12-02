"""Formatting and provenance-badge helpers for consistent dashboard presentation."""

import html
from typing import Any, Optional


def fmt_num(value: Any, decimals: int = 2, unit: str = "") -> str:
    if value is None or value == "":
        return "Unavailable"
    try:
        num = float(value)
        if num == float("inf"):
            return "inf"
        txt = f"{num:.{decimals}f}"
        return f"{txt} {unit}".strip() if unit else txt
    except (TypeError, ValueError):
        return html.escape(str(value))


def fmt_bool(value: Any, true_label: str = "Feasible", false_label: str = "Infeasible") -> str:
    if isinstance(value, bool):
        return true_label if value else false_label
    s = str(value).strip().lower()
    if s in ("true", "1", "yes"):
        return true_label
    if s in ("false", "0", "no"):
        return false_label
    return html.escape(str(value))


def provenance_badge(kind: str, text: Optional[str] = None) -> str:
    styles = {
        "historical": ("#dbeafe", "#1e3a8a", "Generated Data"),
        "predicted": ("#e0f2fe", "#0369a1", "ML Prediction"),
        "simulated": ("#fef3c7", "#92400e", "Simulated Execution"),
        "optimized": ("#dcfce7", "#166534", "Optimized Schedule"),
        "experiment": ("#ede9fe", "#5b21b6", "Experiment Output"),
    }
    bg, fg, default_lbl = styles.get(kind, ("#f1f5f9", "#334155", "Record"))
    lbl = html.escape(text or default_lbl)
    return (
        f'<span class="badge" style="background:{bg};color:{fg};'
        f'border:1px solid {fg}22;">{lbl}</span>'
    )
