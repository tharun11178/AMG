"""Optional static Gantt chart renderer for generated production schedules."""

from html import escape
from pathlib import Path
from typing import Any, Dict, List

from src.scheduling.metrics import ScheduleMetrics
from src.scheduling.schedule_builder import BuiltSchedule

_ORDER_PALETTE: Dict[str, str] = {
    "O001": "#2563eb",
    "O002": "#059669",
    "O003": "#d97706",
    "O004": "#7c3aed",
    "O005": "#dc2626",
}
_FALLBACK_COLORS: List[str] = ["#0891b2", "#be185d", "#4f46e5", "#65a30d", "#ea580c"]


def _color_for_order(order_id: str) -> str:
    if order_id in _ORDER_PALETTE:
        return _ORDER_PALETTE[order_id]
    return _FALLBACK_COLORS[sum(ord(ch) for ch in order_id) % len(_FALLBACK_COLORS)]


def render_gantt_chart(
    built: BuiltSchedule,
    metrics: ScheduleMetrics,
    machines: Dict[str, Dict[str, Any]],
    output_path: Path,
) -> Dict[str, Any]:
    """Render a readable Gantt chart per scheduling algorithm (Matplotlib PNG with SVG fallback)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    machine_ids = sorted(machines.keys())

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.patches as mpatches
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(14, 5.8))
        y_positions = {m_id: idx for idx, m_id in enumerate(machine_ids)}

        for op in built.operations:
            y = y_positions[op.machine_id]
            color = _color_for_order(op.order_id)
            ax.barh(
                y=y,
                width=op.processing_time,
                left=op.start_time,
                height=0.58,
                color=color,
                edgecolor="#ffffff",
                linewidth=1.2,
                alpha=0.92,
            )
            label = op.operation_id if op.processing_time >= 20 else op.operation_id.split("-")[-1]
            ax.text(
                op.start_time + op.processing_time / 2.0,
                y,
                label,
                ha="center",
                va="center",
                color="white",
                fontsize=7.5,
                fontweight="bold",
            )

        ax.axvline(metrics.makespan, color="#0f172a", linestyle="--", linewidth=1.4, label=f"Makespan: {metrics.makespan} min")
        ax.set_yticks(list(y_positions.values()))
        ax.set_yticklabels([f"{m} ({machines[m]['machine_name']})" for m in machine_ids], fontsize=9)
        ax.invert_yaxis()
        ax.set_xlabel("Simulated Time (minutes)", fontsize=10)
        ax.set_title(
            f"AMG-DM Baseline Schedule — {built.algorithm} | Makespan={metrics.makespan} min, Tardiness={metrics.total_tardiness} min, Util={metrics.machine_utilization_pct}%",
            fontsize=11,
            fontweight="bold",
        )
        ax.grid(axis="x", linestyle=":", alpha=0.5)

        seen_orders = sorted({op.order_id for op in built.operations})
        handles = [mpatches.Patch(color=_color_for_order(oid), label=oid) for oid in seen_orders]
        ax.legend(handles=handles, title="Orders", loc="upper right", ncol=max(1, len(seen_orders)), fontsize=8)
        fig.tight_layout()
        fig.savefig(output_path, dpi=150)
        plt.close(fig)
        return {"rendered": True, "backend": "matplotlib", "path": str(output_path)}
    except Exception as exc:
        svg_path = output_path.with_suffix(".svg")
        svg_path.write_text(_render_svg_gantt(built, metrics, machine_ids), encoding="utf-8")
        return {"rendered": True, "backend": "svg_fallback", "fallback_reason": str(exc), "path": str(svg_path)}


def _render_svg_gantt(built: BuiltSchedule, metrics: ScheduleMetrics, machine_ids: List[str]) -> str:
    width = 1100
    row_h = 56
    top_pad = 60
    left_pad = 90
    height = top_pad + row_h * len(machine_ids) + 50
    max_t = max(metrics.makespan, 1.0)
    scale_x = (width - left_pad - 40) / max_t

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#f8fafc"/>',
        f'<text x="{width/2}" y="28" text-anchor="middle" font-family="Arial" font-size="16" font-weight="bold">Gantt — {escape(built.algorithm)} (Makespan={metrics.makespan} min)</text>',
    ]
    y_map = {m: top_pad + idx * row_h for idx, m in enumerate(machine_ids)}
    for m, y in y_map.items():
        parts.append(f'<text x="15" y="{y + 22}" font-family="Arial" font-size="12" font-weight="bold">{escape(m)}</text>')
    for op in built.operations:
        x = left_pad + op.start_time * scale_x
        w = max(2.0, op.processing_time * scale_x)
        y = y_map[op.machine_id]
        c = _color_for_order(op.order_id)
        parts.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="34" fill="{c}" stroke="#fff" rx="3"/>')
        parts.append(f'<text x="{x + w/2:.1f}" y="{y + 21}" text-anchor="middle" font-family="Arial" font-size="9" fill="#fff">{escape(op.operation_id)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)
