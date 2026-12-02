"""Pure-Python SVG chart generator for Phase 10 evaluation visualizations."""

from html import escape
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

COLORS = {
    "linear_regression": "#2563eb",
    "logistic_regression": "#2563eb",
    "random_forest": "#dc2626",
    "mean_baseline": "#64748b",
    "majority_baseline": "#64748b",
    "domain_group_baseline": "#0d9488",
    "ideal": "#0f172a",
    "grid": "#e2e8f0",
    "axis": "#334155",
    "text": "#0f172a",
    "muted": "#475569",
}


def _svg_header(width: int, height: int, title: str) -> List[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width / 2:.1f}" y="28" text-anchor="middle" font-family="Arial, sans-serif" font-size="16" font-weight="bold" fill="{COLORS["text"]}">{escape(title)}</text>',
    ]


def _draw_axes_grid(
    lines: List[str],
    x0: float,
    y0: float,
    pw: float,
    ph: float,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    x_label: str,
    y_label: str,
    n_ticks: int = 5,
) -> None:
    for i in range(n_ticks + 1):
        frac = i / n_ticks
        gx = x0 + frac * pw
        gy = y0 + ph - frac * ph
        xv = x_min + frac * (x_max - x_min)
        yv = y_min + frac * (y_max - y_min)
        lines.append(f'<line x1="{gx:.1f}" y1="{y0:.1f}" x2="{gx:.1f}" y2="{y0 + ph:.1f}" stroke="{COLORS["grid"]}" stroke-width="1"/>')
        lines.append(f'<line x1="{x0:.1f}" y1="{gy:.1f}" x2="{x0 + pw:.1f}" y2="{gy:.1f}" stroke="{COLORS["grid"]}" stroke-width="1"/>')
        lines.append(f'<text x="{gx:.1f}" y="{y0 + ph + 16:.1f}" text-anchor="middle" font-family="Arial" font-size="11" fill="{COLORS["muted"]}">{xv:.2g}</text>')
        lines.append(f'<text x="{x0 - 8:.1f}" y="{gy + 4:.1f}" text-anchor="end" font-family="Arial" font-size="11" fill="{COLORS["muted"]}">{yv:.2g}</text>')

    lines.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="none" stroke="{COLORS["axis"]}" stroke-width="1.5"/>')
    lines.append(f'<text x="{x0 + pw / 2:.1f}" y="{y0 + ph + 38:.1f}" text-anchor="middle" font-family="Arial" font-size="12" font-weight="bold" fill="{COLORS["text"]}">{escape(x_label)}</text>')
    lines.append(
        f'<text x="18" y="{y0 + ph / 2:.1f}" text-anchor="middle" transform="rotate(-90 18 {y0 + ph / 2:.1f})" font-family="Arial" font-size="12" font-weight="bold" fill="{COLORS["text"]}">{escape(y_label)}</text>'
    )


def save_actual_vs_predicted_svg(
    out_path: Path,
    target_name: str,
    unit: str,
    series: Dict[str, List[Dict[str, float]]],
) -> Path:
    width, height = 720, 460
    x0, y0, pw, ph = 75.0, 55.0, 500.0, 340.0
    all_vals = [p["actual"] for pts in series.values() for p in pts] + [p["predicted"] for pts in series.values() for p in pts]
    vmin = min(all_vals)
    vmax = max(all_vals)
    pad = max(1e-3, (vmax - vmin) * 0.08)
    vmin -= pad
    vmax += pad

    lines = _svg_header(width, height, f"Actual vs Predicted — {target_name} ({unit}) [Test Split]")
    _draw_axes_grid(lines, x0, y0, pw, ph, vmin, vmax, vmin, vmax, f"Actual {target_name} ({unit})", f"Predicted {target_name} ({unit})")

    # Ideal y = x diagonal
    lines.append(
        f'<line x1="{x0:.1f}" y1="{y0 + ph:.1f}" x2="{x0 + pw:.1f}" y2="{y0:.1f}" stroke="{COLORS["ideal"]}" stroke-width="1.5" stroke-dasharray="5,4"/>'
    )

    def sx(v: float) -> float:
        return x0 + ((v - vmin) / max(1e-9, vmax - vmin)) * pw

    def sy(v: float) -> float:
        return y0 + ph - ((v - vmin) / max(1e-9, vmax - vmin)) * ph

    legend_y = 75
    for model_name, pts in series.items():
        col = COLORS.get(model_name, "#7c3aed")
        for p in pts:
            lines.append(f'<circle cx="{sx(p["actual"]):.1f}" cy="{sy(p["predicted"]):.1f}" r="4.2" fill="{col}" fill-opacity="0.75"/>')
        lines.append(f'<circle cx="595" cy="{legend_y}" r="5" fill="{col}"/>')
        lines.append(f'<text x="606" y="{legend_y + 4}" font-family="Arial" font-size="11" fill="{COLORS["text"]}">{escape(model_name)}</text>')
        legend_y += 22

    lines.append(f'<line x1="590" y1="{legend_y}" x2="604" y2="{legend_y}" stroke="{COLORS["ideal"]}" stroke-width="1.5" stroke-dasharray="4,3"/>')
    lines.append(f'<text x="608" y="{legend_y + 4}" font-family="Arial" font-size="11" fill="{COLORS["text"]}">Ideal (y = x)</text>')
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def save_residual_vs_predicted_svg(
    out_path: Path,
    target_name: str,
    unit: str,
    series: Dict[str, List[Dict[str, float]]],
) -> Path:
    width, height = 720, 460
    x0, y0, pw, ph = 75.0, 55.0, 500.0, 340.0
    preds = [p["predicted"] for pts in series.values() for p in pts]
    resids = [p["residual"] for pts in series.values() for p in pts]
    x_min, x_max = min(preds), max(preds)
    x_pad = max(1e-3, (x_max - x_min) * 0.08)
    x_min -= x_pad
    x_max += x_pad
    max_abs_r = max(1e-3, max(abs(r) for r in resids) * 1.15)
    y_min, y_max = -max_abs_r, max_abs_r

    lines = _svg_header(width, height, f"Residuals vs Predicted — {target_name} ({unit}) [Test Split]")
    _draw_axes_grid(lines, x0, y0, pw, ph, x_min, x_max, y_min, y_max, f"Predicted {target_name} ({unit})", f"Residual = Actual - Predicted ({unit})")

    zero_y = y0 + ph / 2.0
    lines.append(f'<line x1="{x0:.1f}" y1="{zero_y:.1f}" x2="{x0 + pw:.1f}" y2="{zero_y:.1f}" stroke="{COLORS["ideal"]}" stroke-width="1.5" stroke-dasharray="5,4"/>')

    def sx(v: float) -> float:
        return x0 + ((v - x_min) / max(1e-9, x_max - x_min)) * pw

    def sy(v: float) -> float:
        return y0 + ph - ((v - y_min) / max(1e-9, y_max - y_min)) * ph

    legend_y = 75
    for model_name, pts in series.items():
        col = COLORS.get(model_name, "#7c3aed")
        for p in pts:
            lines.append(f'<circle cx="{sx(p["predicted"]):.1f}" cy="{sy(p["residual"]):.1f}" r="4.2" fill="{col}" fill-opacity="0.75"/>')
        lines.append(f'<circle cx="595" cy="{legend_y}" r="5" fill="{col}"/>')
        lines.append(f'<text x="606" y="{legend_y + 4}" font-family="Arial" font-size="11" fill="{COLORS["text"]}">{escape(model_name)}</text>')
        legend_y += 22

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def save_residual_distribution_svg(
    out_path: Path,
    target_name: str,
    unit: str,
    series: Dict[str, List[Dict[str, float]]],
    n_bins: int = 8,
) -> Path:
    width, height = 720, 440
    x0, y0, pw, ph = 70.0, 55.0, 500.0, 320.0
    all_r = [p["residual"] for pts in series.values() for p in pts]
    r_min, r_max = min(all_r), max(all_r)
    if abs(r_max - r_min) < 1e-6:
        r_min -= 1.0
        r_max += 1.0
    span = r_max - r_min
    bin_w = span / n_bins

    model_names = list(series.keys())
    counts: Dict[str, List[int]] = {m: [0] * n_bins for m in model_names}
    for m, pts in series.items():
        for p in pts:
            idx = min(n_bins - 1, max(0, int((p["residual"] - r_min) / bin_w)))
            counts[m][idx] += 1

    max_cnt = max(1, max(c for c_list in counts.values() for c in c_list))
    lines = _svg_header(width, height, f"Residual Distribution — {target_name} ({unit}) [Test Split]")
    _draw_axes_grid(lines, x0, y0, pw, ph, r_min, r_max, 0.0, float(max_cnt + 1), f"Residual ({unit})", "Observation Count")

    slot_w = pw / n_bins
    sub_w = (slot_w * 0.8) / max(1, len(model_names))
    for b in range(n_bins):
        for m_idx, m_name in enumerate(model_names):
            cnt = counts[m_name][b]
            bh = (cnt / (max_cnt + 1)) * ph
            bx = x0 + b * slot_w + slot_w * 0.1 + m_idx * sub_w
            by = y0 + ph - bh
            col = COLORS.get(m_name, "#7c3aed")
            lines.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{sub_w:.1f}" height="{bh:.1f}" fill="{col}" fill-opacity="0.75"/>')

    legend_y = 75
    for m_name in model_names:
        col = COLORS.get(m_name, "#7c3aed")
        lines.append(f'<rect x="590" y="{legend_y - 6}" width="12" height="12" fill="{col}" fill-opacity="0.75"/>')
        lines.append(f'<text x="608" y="{legend_y + 4}" font-family="Arial" font-size="11" fill="{COLORS["text"]}">{escape(m_name)}</text>')
        legend_y += 22

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def save_grouped_bar_chart_svg(
    out_path: Path,
    title: str,
    y_label: str,
    groups: List[str],
    series: Dict[str, List[float]],
    y_max_override: float = 0.0,
) -> Path:
    width, height = 760, 450
    x0, y0, pw, ph = 75.0, 55.0, 515.0, 330.0
    all_v = [v for vals in series.values() for v in vals]
    y_max = y_max_override if y_max_override > 0 else max(0.01, max(all_v) * 1.15)

    lines = _svg_header(width, height, title)
    _draw_axes_grid(lines, x0, y0, pw, ph, 0.0, float(len(groups)), 0.0, y_max, "Target / Metric Group", y_label, n_ticks=5)

    # Cover numeric x-ticks with clean group labels
    lines.append(f'<rect x="{x0 - 10:.1f}" y="{y0 + ph + 2:.1f}" width="{pw + 25:.1f}" height="24" fill="#ffffff"/>')

    series_names = list(series.keys())
    slot_w = pw / max(1, len(groups))
    bar_w = (slot_w * 0.78) / max(1, len(series_names))

    for g_idx, g_label in enumerate(groups):
        gx = x0 + g_idx * slot_w
        lines.append(
            f'<text x="{gx + slot_w / 2:.1f}" y="{y0 + ph + 17:.1f}" text-anchor="middle" font-family="Arial" font-size="11" fill="{COLORS["text"]}">{escape(g_label)}</text>'
        )
        for s_idx, s_name in enumerate(series_names):
            val = series[s_name][g_idx]
            bh = min(ph, max(0.0, (val / y_max) * ph))
            bx = gx + slot_w * 0.11 + s_idx * bar_w
            by = y0 + ph - bh
            col = COLORS.get(s_name, "#0284c7")
            lines.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w - 2:.1f}" height="{bh:.1f}" fill="{col}"/>')
            lines.append(
                f'<text x="{bx + (bar_w - 2) / 2:.1f}" y="{max(y0 + 12, by - 4):.1f}" text-anchor="middle" font-family="Arial" font-size="9" fill="{COLORS["text"]}">{val:.3g}</text>'
            )

    legend_y = 75
    for s_name in series_names:
        col = COLORS.get(s_name, "#0284c7")
        lines.append(f'<rect x="605" y="{legend_y - 6}" width="12" height="12" fill="{col}"/>')
        lines.append(f'<text x="622" y="{legend_y + 4}" font-family="Arial" font-size="11" fill="{COLORS["text"]}">{escape(s_name)}</text>')
        legend_y += 22

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def save_confusion_matrix_svg(
    out_path: Path,
    matrices: Dict[str, Dict[str, int]],
) -> Path:
    width, height = 740, 380
    lines = _svg_header(width, height, "Quality Classification Confusion Matrices (Test Split, n=30, 3 defects)")

    panel_x = 55
    for model_name, cm in matrices.items():
        lines.append(
            f'<text x="{panel_x + 140}" y="68" text-anchor="middle" font-family="Arial" font-size="13" font-weight="bold" fill="{COLORS["text"]}">{escape(model_name)}</text>'
        )
        cells = [
            (0, 0, f"TN: {cm['tn']}", "#dbeafe"),
            (1, 0, f"FP: {cm['fp']}", "#fee2e2"),
            (0, 1, f"FN: {cm['fn']}", "#fecaca"),
            (1, 1, f"TP: {cm['tp']}", "#bbf7d0"),
        ]
        for col_i, row_i, label, fill in cells:
            cx = panel_x + 40 + col_i * 110
            cy = 95 + row_i * 95
            lines.append(f'<rect x="{cx}" y="{cy}" width="106" height="90" fill="{fill}" stroke="#334155" stroke-width="1.2"/>')
            lines.append(f'<text x="{cx + 53}" y="{cy + 50}" text-anchor="middle" font-family="Arial" font-size="14" font-weight="bold" fill="#0f172a">{label}</text>')

        lines.append(f'<text x="{panel_x + 93}" y="88" text-anchor="middle" font-family="Arial" font-size="11" fill="{COLORS["muted"]}">Pred: 0</text>')
        lines.append(f'<text x="{panel_x + 203}" y="88" text-anchor="middle" font-family="Arial" font-size="11" fill="{COLORS["muted"]}">Pred: 1</text>')
        lines.append(f'<text x="{panel_x + 25}" y="145" text-anchor="end" font-family="Arial" font-size="11" fill="{COLORS["muted"]}">Act: 0</text>')
        lines.append(f'<text x="{panel_x + 25}" y="240" text-anchor="end" font-family="Arial" font-size="11" fill="{COLORS["muted"]}">Act: 1</text>')
        panel_x += 340

    lines.append(
        f'<text x="{width / 2:.1f}" y="335" text-anchor="middle" font-family="Arial" font-size="11" fill="{COLORS["muted"]}">Both models predicted 0 defects (TP=0, FN=3) at threshold 0.5 due to V1 positive scarcity (3 train defects).</text>'
    )
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def save_roc_pr_curves_svg(
    out_path: Path,
    curves: Dict[str, Dict[str, Any]],
) -> Path:
    width, height = 820, 420
    lines = _svg_header(width, height, "Quality Classification — ROC Curve & Precision-Recall Curve (Test Split)")

    # Left panel: ROC
    lx0, ly0, pw, ph = 65.0, 70.0, 290.0, 270.0
    _draw_axes_grid(lines, lx0, ly0, pw, ph, 0.0, 1.0, 0.0, 1.0, "False Positive Rate", "True Positive Rate", n_ticks=5)
    lines.append(f'<line x1="{lx0:.1f}" y1="{ly0 + ph:.1f}" x2="{lx0 + pw:.1f}" y2="{ly0:.1f}" stroke="{COLORS["muted"]}" stroke-dasharray="4,4"/>')

    # Right panel: PR
    rx0, ry0 = 435.0, 70.0
    _draw_axes_grid(lines, rx0, ry0, pw, ph, 0.0, 1.0, 0.0, 1.0, "Recall", "Precision", n_ticks=5)

    legend_y = 85
    for model_name, data in curves.items():
        col = COLORS.get(model_name, "#7c3aed")
        roc_pts = " ".join(f"{lx0 + p['fpr'] * pw:.1f},{ly0 + ph - p['tpr'] * ph:.1f}" for p in data.get("roc_curve", []))
        if roc_pts:
            lines.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.2" points="{roc_pts}"/>')
        pr_pts = " ".join(f"{rx0 + p['recall'] * pw:.1f},{ry0 + ph - p['precision'] * ph:.1f}" for p in data.get("pr_curve", []))
        if pr_pts:
            lines.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.2" points="{pr_pts}"/>')

        lines.append(f'<rect x="740" y="{legend_y - 6}" width="12" height="12" fill="{col}"/>')
        lines.append(f'<text x="757" y="{legend_y + 4}" font-family="Arial" font-size="10" fill="{COLORS["text"]}">{escape(model_name)}</text>')
        legend_y += 18
        lines.append(f'<text x="740" y="{legend_y + 2}" font-family="Arial" font-size="9" fill="{COLORS["muted"]}">ROC={data.get("roc_auc")}, PR={data.get("pr_auc")}</text>')
        legend_y += 20

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path
