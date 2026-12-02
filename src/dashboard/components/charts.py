"""Pure-Python interactive SVG visualization builders (Gantt, Genome Graph, Pareto Scatter, Bars)."""

import html
from typing import Any, Dict, List, Optional, Sequence, Tuple


def render_gantt_svg(
    operations: Sequence[Dict[str, Any]],
    title: str = "Schedule Gantt Timeline",
    outages: Optional[Sequence[Dict[str, Any]]] = None,
    highlight_ops: Optional[Dict[str, str]] = None,
    resched_time: Optional[float] = None,
) -> str:
    """Render an interactive hover-tooltip SVG Gantt chart across factory machines."""
    if not operations:
        return '<div class="empty-chart">No scheduled operations available for Gantt rendering.</div>'

    machines = sorted({str(op["machine_id"]) for op in operations} | {f"M0{i}" for i in range(1, 5)})
    max_t = max([float(op["end_time"]) for op in operations] + [420.0]) * 1.05
    w, pad_l, pad_r, pad_t, pad_b = 940, 68, 24, 48, 36
    row_h = 38
    plot_h = len(machines) * row_h
    h = pad_t + plot_h + pad_b
    plot_w = w - pad_l - pad_r
    order_palette = {
        "O001": "#1d4ed8",
        "O002": "#15803d",
        "O003": "#b45309",
        "O004": "#6d28d9",
        "O005": "#0e7490",
    }

    def tx(t: float) -> float:
        return pad_l + (t / max_t) * plot_w

    lines = [
        f'<svg class="chart-svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{html.escape(title)}">',
        f'<rect width="{w}" height="{h}" fill="#ffffff" rx="6"/>',
        f'<text x="{pad_l}" y="24" font-size="14" font-weight="bold" fill="#0f172a">{html.escape(title)}</text>',
    ]
    # Vertical grid ticks
    for idx in range(7):
        val = (max_t * idx) / 6.0
        x = tx(val)
        lines.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{pad_t + plot_h}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<text x="{x:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" font-size="10" fill="#475569">{val:.0f}m</text>')

    # Machine rows
    m_idx_map = {m: i for i, m in enumerate(machines)}
    for i, m in enumerate(machines):
        y = pad_t + i * row_h
        bg = "#f8fafc" if i % 2 == 0 else "#ffffff"
        lines.append(f'<rect x="{pad_l}" y="{y}" width="{plot_w}" height="{row_h}" fill="{bg}" stroke="#e2e8f0" stroke-width="0.6"/>')
        lines.append(f'<text x="{pad_l - 8}" y="{y + row_h / 2 + 4:.1f}" text-anchor="end" font-size="11" font-weight="bold" fill="#1e293b">{html.escape(m)}</text>')

    # Disruption outage overlays
    if outages:
        for ev in outages:
            mid = str(ev.get("machine_id") or "")
            if mid in m_idx_map:
                os_t = float(ev["event_start_time"])
                oe_t = float(ev.get("recovery_time") or os_t + float(ev.get("event_duration", 0.0)))
                ry = pad_t + m_idx_map[mid] * row_h + 3
                ox = tx(os_t)
                ow = max(3.0, tx(oe_t) - ox)
                lines.append(
                    f'<rect x="{ox:.1f}" y="{ry:.1f}" width="{ow:.1f}" height="{row_h - 6}" '
                    f'fill="#fee2e2" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="4,2">'
                    f'<title>Disruption {html.escape(str(ev.get("event_id","")))} ({html.escape(str(ev.get("event_type","")))}) {os_t:.1f}-{oe_t:.1f} min</title></rect>'
                )

    # Operation bars
    for op in operations:
        mid = str(op["machine_id"])
        if mid not in m_idx_map:
            continue
        oid = str(op["operation_id"])
        ord_id = str(op.get("order_id", ""))
        st = float(op["start_time"])
        en = float(op["end_time"])
        bx = tx(st)
        bw = max(2.5, tx(en) - bx)
        by = pad_t + m_idx_map[mid] * row_h + 6
        bh = row_h - 12
        fill = order_palette.get(ord_id, "#334155")
        h_flag = (highlight_ops or {}).get(oid, "")
        stroke = "#f59e0b" if h_flag in ("MOVED", "REASSIGNED", "AFFECTED") else "#0f172a"
        sw = "2.2" if h_flag in ("MOVED", "REASSIGNED", "AFFECTED") else "0.8"
        tip = f"{oid} ({ord_id}) on {mid}: {st:.2f}-{en:.2f} min" + (f" [{h_flag}]" if h_flag else "")
        lines.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh}" fill="{fill}" fill-opacity="0.9" '
            f'stroke="{stroke}" stroke-width="{sw}" rx="3"><title>{html.escape(tip)}</title></rect>'
        )
        if bw > 28:
            lines.append(f'<text x="{bx + bw / 2:.1f}" y="{by + bh / 2 + 3.5:.1f}" text-anchor="middle" font-size="9" fill="#ffffff">{html.escape(oid)}</text>')

    if resched_time is not None:
        rx = tx(resched_time)
        lines.append(f'<line x1="{rx:.1f}" y1="{pad_t}" x2="{rx:.1f}" y2="{pad_t + plot_h}" stroke="#b91c1c" stroke-width="1.6" stroke-dasharray="5,3"/>')

    lines.append("</svg>")
    return "\n".join(lines)


def render_focused_genome_svg(
    nodes: Sequence[Dict[str, Any]],
    edges: Sequence[Dict[str, Any]],
    center_node: str,
    title: str = "Focused Manufacturing Genome Subgraph",
) -> str:
    """Render layered interactive SVG knowledge graph grouped by node type."""
    if not nodes:
        return '<div class="empty-chart">No Genome subgraph nodes selected.</div>'

    tier_order = ["Order", "Product", "Material", "Operation", "Process", "Machine", "Tool"]
    type_colors = {
        "Order": ("#dbeafe", "#1e3a8a"),
        "Product": ("#e0e7ff", "#3730a3"),
        "Material": ("#f3e8ff", "#6b21a8"),
        "Operation": ("#fef3c7", "#92400e"),
        "Process": ("#ccfbf1", "#115e59"),
        "Machine": ("#dcfce7", "#166534"),
        "Tool": ("#fee2e2", "#991b1b"),
    }
    by_tier: Dict[str, List[Dict[str, Any]]] = {t: [] for t in tier_order}
    for n in nodes:
        t = str(n.get("node_type", "Operation"))
        by_tier.setdefault(t, []).append(n)
    active_tiers = [t for t in tier_order if by_tier.get(t)]

    w = 940
    max_per_col = max([len(by_tier[t]) for t in active_tiers] + [1])
    h = max(320, 90 + max_per_col * 56)
    col_w = (w - 80) / max(1, len(active_tiers))

    coords: Dict[str, Tuple[float, float]] = {}
    for c_idx, t in enumerate(active_tiers):
        col_nodes = by_tier[t]
        x = 50 + (c_idx + 0.5) * col_w
        step_y = (h - 70) / (len(col_nodes) + 1)
        for r_idx, n in enumerate(col_nodes):
            coords[str(n["node_id"])] = (x, 45 + (r_idx + 1) * step_y)

    lines = [
        f'<svg class="chart-svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{html.escape(title)}">',
        '<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">'
        '<polygon points="0 0, 7 3.5, 0 7" fill="#64748b"/></marker></defs>',
        f'<rect width="{w}" height="{h}" fill="#ffffff" rx="6"/>',
        f'<text x="18" y="24" font-size="14" font-weight="bold" fill="#0f172a">{html.escape(title)}</text>',
    ]

    for c_idx, t in enumerate(active_tiers):
        x = 50 + (c_idx + 0.5) * col_w
        lines.append(f'<text x="{x:.1f}" y="44" text-anchor="middle" font-size="11" font-weight="bold" fill="#475569">{html.escape(t)}</text>')

    for e in edges:
        s, tgt = str(e["source"]), str(e["target"])
        if s in coords and tgt in coords:
            x1, y1 = coords[s]
            x2, y2 = coords[tgt]
            rel = str(e.get("relationship", ""))
            lines.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="#94a3b8" stroke-width="1.3" marker-end="url(#arrow)">'
                f'<title>{html.escape(s)} --[{html.escape(rel)}]-&gt; {html.escape(tgt)}</title></line>'
            )

    for n in nodes:
        nid = str(n["node_id"])
        if nid not in coords:
            continue
        x, y = coords[nid]
        nt = str(n.get("node_type", "Operation"))
        bg, fg = type_colors.get(nt, ("#f1f5f9", "#0f172a"))
        is_center = nid == center_node
        bw, bh = 112, 30
        lines.append(
            f'<rect x="{x - bw/2:.1f}" y="{y - bh/2:.1f}" width="{bw}" height="{bh}" rx="6" '
            f'fill="{bg}" stroke="{fg}" stroke-width="{"2.6" if is_center else "1.2"}">'
            f'<title>{html.escape(nid)} ({html.escape(nt)})</title></rect>'
        )
        short = str(n.get("entity_id", nid))[:14]
        lines.append(
            f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="{fg}">{html.escape(short)}</text>'
        )

    lines.append("</svg>")
    return "\n".join(lines)


def render_pareto_scatter_svg(
    solutions: Sequence[Dict[str, Any]],
    x_key: str,
    y_key: str,
    x_label: str,
    y_label: str,
    selected_id: Optional[str] = None,
    title: str = "Pareto Trade-Off Scatter",
) -> str:
    """Render an interactive scatter plot highlighting Pareto solutions and optional selected solution."""
    if not solutions:
        return '<div class="empty-chart">No Pareto solutions available.</div>'

    w, h, pad_l, pad_r, pad_t, pad_b = 450, 300, 62, 24, 38, 44
    plot_w, plot_h = w - pad_l - pad_r, h - pad_t - pad_b
    xs = [float(s[x_key]) for s in solutions]
    ys = [float(s[y_key]) for s in solutions]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx = max(1e-6, max_x - min_x)
    dy = max(1e-6, max_y - min_y)

    def sx(v: float) -> float:
        return pad_l + ((v - min_x) / dx) * plot_w * 0.9 + plot_w * 0.05

    def sy(v: float) -> float:
        return pad_t + plot_h - (((v - min_y) / dy) * plot_h * 0.88 + plot_h * 0.06)

    lines = [
        f'<svg class="chart-svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{html.escape(title)}">',
        f'<rect width="{w}" height="{h}" fill="#ffffff" rx="6"/>',
        f'<text x="{pad_l}" y="22" font-size="13" font-weight="bold" fill="#0f172a">{html.escape(title)}</text>',
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#64748b"/>',
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{w - pad_r}" y2="{pad_t + plot_h}" stroke="#64748b"/>',
        f'<text x="{pad_l + plot_w / 2:.1f}" y="{h - 8}" text-anchor="middle" font-size="10.5" fill="#334155">{html.escape(x_label)}</text>',
        f'<text x="16" y="{pad_t + plot_h / 2:.1f}" transform="rotate(-90 16,{pad_t + plot_h / 2:.1f})" text-anchor="middle" font-size="10.5" fill="#334155">{html.escape(y_label)}</text>',
        f'<text x="{pad_l}" y="{pad_t + plot_h + 15}" font-size="9" fill="#475569">{min_x:.1f}</text>',
        f'<text x="{w - pad_r}" y="{pad_t + plot_h + 15}" text-anchor="end" font-size="9" fill="#475569">{max_x:.1f}</text>',
        f'<text x="{pad_l - 6}" y="{pad_t + plot_h}" text-anchor="end" font-size="9" fill="#475569">{min_y:.1f}</text>',
        f'<text x="{pad_l - 6}" y="{pad_t + 8}" text-anchor="end" font-size="9" fill="#475569">{max_y:.1f}</text>',
    ]

    for s in sorted(solutions, key=lambda r: float(r[x_key])):
        sid = str(s["solution_id"])
        cx, cy = sx(float(s[x_key])), sy(float(s[y_key]))
        is_sel = selected_id == sid
        col = "#dc2626" if is_sel else "#2563eb"
        r = 6.5 if is_sel else 4.5
        lines.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{col}" stroke="#ffffff" stroke-width="1.2">'
            f'<title>{html.escape(sid)}: {x_key}={float(s[x_key]):.2f}, {y_key}={float(s[y_key]):.2f}</title></circle>'
        )
        if is_sel:
            lines.append(f'<text x="{cx + 8:.1f}" y="{cy - 4:.1f}" font-size="9.5" font-weight="bold" fill="#dc2626">{html.escape(sid)}</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def render_horizontal_bars_svg(
    items: Sequence[Tuple[str, float]],
    title: str,
    unit: str = "",
    color: str = "#2563eb",
) -> str:
    """Render clean horizontal bar comparison chart."""
    if not items:
        return '<div class="empty-chart">No data available for bar chart.</div>'
    max_v = max([abs(float(v)) for _, v in items] + [1e-6])
    row_h = 26
    pad_l, pad_r, pad_t, pad_b = 180, 70, 38, 16
    h = pad_t + len(items) * row_h + pad_b
    w = 640
    plot_w = w - pad_l - pad_r

    lines = [
        f'<svg class="chart-svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{html.escape(title)}">',
        f'<rect width="{w}" height="{h}" fill="#ffffff" rx="6"/>',
        f'<text x="14" y="23" font-size="13" font-weight="bold" fill="#0f172a">{html.escape(title)}</text>',
    ]
    for i, (lbl, val) in enumerate(items):
        y = pad_t + i * row_h + 4
        bw = max(2.0, (abs(float(val)) / max_v) * plot_w)
        lines.append(f'<text x="{pad_l - 8}" y="{y + 13}" text-anchor="end" font-size="10.5" fill="#1e293b">{html.escape(str(lbl)[:26])}</text>')
        lines.append(f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="17" fill="{color}" rx="3"><title>{html.escape(str(lbl))}: {float(val):.4f} {html.escape(unit)}</title></rect>')
        lines.append(f'<text x="{pad_l + bw + 6:.1f}" y="{y + 13}" font-size="10" fill="#334155">{float(val):.3f} {html.escape(unit)}</text>')
    lines.append("</svg>")
    return "\n".join(lines)
