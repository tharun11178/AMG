"""Header banner component showing active page title, subtitle, and provenance."""

import html
from src.dashboard.navigation import NavItem
from src.dashboard.utils.formatting import provenance_badge


def render_header(nav_item: NavItem, provenance_kind: str = "experiment") -> str:
    return f"""
<header class="page-header">
  <div>
    <div class="breadcrumb">AMG-DM &rsaquo; Dynamic Manufacturing Decision Support &rsaquo; {html.escape(nav_item.title)}</div>
    <h1>{html.escape(nav_item.title)} {provenance_badge(provenance_kind)}</h1>
    <p class="subtitle">{html.escape(nav_item.subtitle)}</p>
  </div>
  <div class="header-meta">
    <span class="pill">Factory: Flexible Job Shop (M01–M04, V1)</span>
    <span class="pill">Synthetic Benchmark</span>
  </div>
</header>
"""
