"""Sidebar navigation component for all 10 AMG-DM dashboard sections."""

import html
from src.dashboard.navigation import NAV_ITEMS


def render_sidebar(active_slug: str) -> str:
    links = []
    for idx, item in enumerate(NAV_ITEMS, start=1):
        cls = "nav-link active" if item.slug == active_slug else "nav-link"
        links.append(
            f'<a class="{cls}" href="{html.escape(item.path)}">'
            f'<span class="nav-num">{idx:02d}</span><span>{html.escape(item.short_label)}</span></a>'
        )
    return f"""
<aside class="sidebar">
  <div class="brand">
    <div class="brand-title">AMG-DM</div>
    <div class="brand-sub">Adaptive Manufacturing Genome</div>
  </div>
  <nav class="nav-menu">{''.join(links)}</nav>
  <div class="sidebar-footer">
    <div><strong>Provenance Legend</strong></div>
    <div class="legend-item"><span class="dot" style="background:#1e3a8a"></span>Generated Data</div>
    <div class="legend-item"><span class="dot" style="background:#0369a1"></span>ML Prediction</div>
    <div class="legend-item"><span class="dot" style="background:#92400e"></span>Simulated Exec</div>
    <div class="legend-item"><span class="dot" style="background:#166534"></span>Optimized Sched</div>
  </div>
</aside>
"""
