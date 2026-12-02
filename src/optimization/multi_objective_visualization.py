"""Pure-Python SVG multi-objective visualization suite for Phase 12 NSGA-II."""

from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


def _svg_base(width: int, height: int, title: str, subtitle: str = "") -> List[str]:
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width/2:.1f}" y="26" text-anchor="middle" font-family="Arial, sans-serif" font-size="15" font-weight="bold" fill="#0f172a">{escape(title)}</text>',
    ]
    if subtitle:
        lines.append(
            f'<text x="{width/2:.1f}" y="44" text-anchor="middle" font-family="Arial, sans-serif" font-size="11" fill="#475569">{escape(subtitle)}</text>'
        )
    return lines


def _axes_box(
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
) -> Tuple[Any, Any]:
    for i in range(6):
        f = i / 5.0
        gx = x0 + f * pw
        gy = y0 + ph - f * ph
        xv = x_min + f * (x_max - x_min)
        yv = y_min + f * (y_max - y_min)
        lines.append(f'<line x1="{gx:.1f}" y1="{y0:.1f}" x2="{gx:.1f}" y2="{y0+ph:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<line x1="{x0:.1f}" y1="{gy:.1f}" x2="{x0+pw:.1f}" y2="{gy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<text x="{gx:.1f}" y="{y0+ph+16:.1f}" text-anchor="middle" font-family="Arial" font-size="10" fill="#475569">{xv:.1f}</text>')
        lines.append(f'<text x="{x0-8:.1f}" y="{gy+4:.1f}" text-anchor="end" font-family="Arial" font-size="10" fill="#475569">{yv:.1f}</text>')

    lines.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="none" stroke="#334155" stroke-width="1.4"/>')
    lines.append(f'<text x="{x0+pw/2:.1f}" y="{y0+ph+36:.1f}" text-anchor="middle" font-family="Arial" font-size="12" font-weight="bold" fill="#0f172a">{escape(x_label)}</text>')
    lines.append(f'<text x="18" y="{y0+ph/2:.1f}" text-anchor="middle" transform="rotate(-90 18 {y0+ph/2:.1f})" font-family="Arial" font-size="12" font-weight="bold" fill="#0f172a">{escape(y_label)}</text>')

    def sx(v: float) -> float:
        return x0 + ((v - x_min) / max(1e-9, x_max - x_min)) * pw

    def sy(v: float) -> float:
        return y0 + ph - ((v - y_min) / max(1e-9, y_max - y_min)) * ph

    return sx, sy


def save_2d_pareto_scatter_svg(
    out_path: Path,
    title: str,
    x_label: str,
    y_label: str,
    pareto_points: List[Tuple[float, float, str]],
    population_points: Optional[List[Tuple[float, float]]] = None,
    reference_markers: Optional[List[Tuple[float, float, str, str]]] = None,
) -> Path:
    """Render 2D objective projection showing Pareto front, dominated background, & GA/baseline markers."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 780, 460
    x0, y0, pw, ph = 78.0, 60.0, 520.0, 330.0

    xs = [p[0] for p in pareto_points] + [p[0] for p in (population_points or [])] + [m[0] for m in (reference_markers or [])]
    ys = [p[1] for p in pareto_points] + [p[1] for p in (population_points or [])] + [m[1] for m in (reference_markers or [])]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    dx = max(1e-2, (x_max - x_min) * 0.08)
    dy = max(1e-2, (y_max - y_min) * 0.08)
    if abs(y_max - y_min) < 1e-6:
        y_min = max(0.0, y_min - 1.0)
        y_max = y_max + 5.0
    else:
        y_min -= dy
        y_max += dy
    x_min -= dx
    x_max += dx

    lines = _svg_base(width, height, title, "Lower values along both axes represent better minimization performance")
    sx, sy = _axes_box(lines, x0, y0, pw, ph, x_min, x_max, y_min, y_max, x_label, y_label)

    if population_points:
        for px, py in population_points:
            lines.append(f'<circle cx="{sx(px):.1f}" cy="{sy(py):.1f}" r="3.2" fill="#94a3b8" fill-opacity="0.45"/>')

    # Connect sorted Pareto points softly to highlight trade-off front
    sorted_pf = sorted(pareto_points, key=lambda t: (t[0], t[1]))
    if len(sorted_pf) >= 2:
        pts_str = " ".join(f"{sx(px):.1f},{sy(py):.1f}" for px, py, _ in sorted_pf)
        lines.append(f'<polyline fill="none" stroke="#93c5fd" stroke-width="1.5" stroke-dasharray="4,3" points="{pts_str}"/>')

    for px, py, _ in sorted_pf:
        lines.append(f'<circle cx="{sx(px):.1f}" cy="{sy(py):.1f}" r="5.0" fill="#2563eb" stroke="#ffffff" stroke-width="1"/>')

    ly = 80
    lines.append(f'<circle cx="622" cy="{ly}" r="5" fill="#2563eb"/>')
    lines.append(f'<text x="633" y="{ly+4}" font-family="Arial" font-size="11" fill="#0f172a">NSGA-II Pareto Front</text>')
    ly += 22
    if population_points:
        lines.append(f'<circle cx="622" cy="{ly}" r="4" fill="#94a3b8" fill-opacity="0.6"/>')
        lines.append(f'<text x="633" y="{ly+4}" font-family="Arial" font-size="11" fill="#0f172a">Population (Rank>=2)</text>')
        ly += 22

    if reference_markers:
        for rx, ry, r_label, r_col in reference_markers:
            cx, cy = sx(rx), sy(ry)
            lines.append(f'<polygon points="{cx:.1f},{cy-6:.1f} {cx+6:.1f},{cy:.1f} {cx:.1f},{cy+6:.1f} {cx-6:.1f},{cy:.1f}" fill="{r_col}" stroke="#0f172a" stroke-width="0.9"/>')
            lines.append(f'<polygon points="622,{ly-5} 627,{ly} 622,{ly+5} 617,{ly}" fill="{r_col}" stroke="#0f172a" stroke-width="0.8"/>')
            lines.append(f'<text x="633" y="{ly+4}" font-family="Arial" font-size="10" fill="#0f172a">{escape(r_label)}</text>')
            ly += 20

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def save_parallel_coordinates_svg(
    out_path: Path,
    pareto_objs: List[Tuple[float, float, float, float]],
) -> Path:
    """Render 4-axis parallel coordinates plot of normalized non-dominated Pareto objectives."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 780, 440
    lines = _svg_base(width, height, "NSGA-II Pareto Front — 4-Objective Parallel Coordinates", "Each polyline shows one feasible trade-off schedule across all 4 minimization goals")
    labels = ["Makespan (min)", "Tardiness (min)", "Cost (INR)", "Energy (kWh)"]
    xs = [95.0, 280.0, 465.0, 650.0]
    y_top, y_bot = 80.0, 360.0

    mins = [min(o[m] for o in pareto_objs) for m in range(4)]
    maxs = [max(o[m] for o in pareto_objs) for m in range(4)]

    for m, ax in enumerate(xs):
        lines.append(f'<line x1="{ax}" y1="{y_top}" x2="{ax}" y2="{y_bot}" stroke="#334155" stroke-width="2"/>')
        lines.append(f'<text x="{ax}" y="{y_top-12}" text-anchor="middle" font-family="Arial" font-size="11" font-weight="bold" fill="#0f172a">{labels[m]}</text>')
        lines.append(f'<text x="{ax}" y="{y_bot+18}" text-anchor="middle" font-family="Arial" font-size="10" fill="#059669">Best: {mins[m]:.2f}</text>')
        lines.append(f'<text x="{ax}" y="{y_top+4}" text-anchor="start" dx="6" font-family="Arial" font-size="10" fill="#dc2626">Max: {maxs[m]:.2f}</text>')

    for idx, o in enumerate(pareto_objs):
        pts = []
        for m, ax in enumerate(xs):
            span = maxs[m] - mins[m]
            norm = (o[m] - mins[m]) / span if span > 1e-9 else 0.0
            # Place best (0.0) at bottom (preferred direction), max (1.0) at top
            py = y_bot - norm * (y_bot - y_top)
            pts.append(f"{ax:.1f},{py:.1f}")
        col = "#2563eb" if idx % 2 == 0 else "#0891b2"
        lines.append(f'<polyline fill="none" stroke="{col}" stroke-opacity="0.65" stroke-width="1.8" points="{" ".join(pts)}"/>')

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def save_3d_pareto_isometric_svg(
    out_path: Path,
    pareto_objs: List[Tuple[float, float, float, float]],
) -> Path:
    """Render isometric 3D projection of (Makespan, Cost, Energy) on Pareto front."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 760, 480
    lines = _svg_base(width, height, "3D Pareto Front Projection (Makespan vs Cost vs Energy)", "Normalized 3D isometric scatter with vertical drop lines onto the Cost-Makespan floor")

    ms = [o[0] for o in pareto_objs]
    cs = [o[2] for o in pareto_objs]
    es = [o[3] for o in pareto_objs]
    m_lo, m_hi = min(ms), max(ms)
    c_lo, c_hi = min(cs), max(cs)
    e_lo, e_hi = min(es), max(es)

    def norm(v: float, lo: float, hi: float) -> float:
        return (v - lo) / max(1e-9, hi - lo)

    cx0, cy0 = 380.0, 355.0

    def iso(nx: float, ny: float, nz: float) -> Tuple[float, float]:
        px = cx0 + (nx - ny) * 210.0
        py = cy0 - (nx + ny) * 90.0 - nz * 175.0
        return px, py

    # Draw 3D bounding floor/back axes
    o000 = iso(0, 0, 0)
    o100 = iso(1, 0, 0)
    o010 = iso(0, 1, 0)
    o110 = iso(1, 1, 0)
    o001 = iso(0, 0, 1)
    for a, b in ((o000, o100), (o000, o010), (o100, o110), (o010, o110), (o000, o001)):
        lines.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="#64748b" stroke-width="1.3"/>')

    lines.append(f'<text x="{o100[0]+12:.1f}" y="{o100[1]+10:.1f}" font-family="Arial" font-size="11" font-weight="bold" fill="#0f172a">Makespan ({m_lo:.1f}–{m_hi:.1f} min)</text>')
    lines.append(f'<text x="{o010[0]-12:.1f}" y="{o010[1]+10:.1f}" text-anchor="end" font-family="Arial" font-size="11" font-weight="bold" fill="#0f172a">Cost ({c_lo:.0f}–{c_hi:.0f} INR)</text>')
    lines.append(f'<text x="{o001[0]:.1f}" y="{o001[1]-10:.1f}" text-anchor="middle" font-family="Arial" font-size="11" font-weight="bold" fill="#0f172a">Energy ({e_lo:.1f}–{e_hi:.1f} kWh)</text>')

    for m_v, _, c_v, e_v in pareto_objs:
        nx = norm(m_v, m_lo, m_hi)
        ny = norm(c_v, c_lo, c_hi)
        nz = norm(e_v, e_lo, e_hi)
        top = iso(nx, ny, nz)
        floor = iso(nx, ny, 0.0)
        lines.append(f'<line x1="{floor[0]:.1f}" y1="{floor[1]:.1f}" x2="{top[0]:.1f}" y2="{top[1]:.1f}" stroke="#cbd5e1" stroke-width="1"/>')
        lines.append(f'<circle cx="{top[0]:.1f}" cy="{top[1]:.1f}" r="5.2" fill="#2563eb" stroke="#ffffff" stroke-width="1"/>')

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def save_hv_and_front_progress_svg(
    out_path: Path,
    history: List[Dict[str, Any]],
    seed: int,
) -> Path:
    """Plot Normalized Hypervolume and Front-1 Pareto Count progression by generation."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 780, 440
    x0, y0, pw, ph = 75.0, 58.0, 520.0, 315.0
    gens = [int(h["generation"]) for h in history]
    hvs = [float(h["hypervolume_norm"]) for h in history]
    pf_counts = [int(h["pareto_front_size"]) for h in history]

    max_gen = max(1, max(gens))
    hv_min = min(hvs) * 0.95
    hv_max = max(0.01, max(hvs) * 1.05)

    lines = _svg_base(width, height, f"NSGA-II Convergence Progress (Seed {seed})", "Normalized 4D Hypervolume (fixed reference box) & Front-1 Size across generations")
    sx, sy = _axes_box(lines, x0, y0, pw, ph, 1.0, float(max_gen), hv_min, hv_max, "Generation", "Normalized 4D Hypervolume")

    pts_hv = " ".join(f"{sx(g):.1f},{sy(v):.1f}" for g, v in zip(gens, hvs))
    lines.append(f'<polyline fill="none" stroke="#2563eb" stroke-width="2.5" points="{pts_hv}"/>')

    # Overlay Pareto count scaled cleanly on [0, max(population_size)] inside plot frame
    pop_max = max(50, max(pf_counts))
    pts_pf = " ".join(
        f"{sx(g):.1f},{y0 + ph - (c / pop_max) * ph:.1f}" for g, c in zip(gens, pf_counts)
    )
    lines.append(f'<polyline fill="none" stroke="#059669" stroke-width="1.8" stroke-dasharray="4,3" points="{pts_pf}"/>')

    lines.append('<line x1="615" y1="85" x2="640" y2="85" stroke="#2563eb" stroke-width="2.5"/>')
    lines.append('<text x="646" y="89" font-family="Arial" font-size="11" fill="#0f172a">Norm Hypervolume</text>')
    lines.append('<line x1="615" y1="110" x2="640" y2="110" stroke="#059669" stroke-width="1.8" stroke-dasharray="4,3"/>')
    lines.append(f'<text x="646" y="114" font-family="Arial" font-size="11" fill="#0f172a">Front-1 Count (/{pop_max})</text>')
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path
