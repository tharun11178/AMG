"""Master responsive HTML shell combining sidebar, header, CSS theme, and page content."""

import html

from src.dashboard.components.header import render_header
from src.dashboard.components.sidebar import render_sidebar
from src.dashboard.navigation import NavItem


def render_page_shell(
    nav_item: NavItem,
    body_html: str,
    provenance_kind: str = "experiment",
) -> str:
    sidebar = render_sidebar(nav_item.slug)
    header = render_header(nav_item, provenance_kind=provenance_kind)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AMG-DM — {html.escape(nav_item.title)}</title>
  <style>
    :root {{
      --bg: #f8fafc; --card: #ffffff; --primary: #1e3a8a; --accent: #2563eb;
      --secondary: #dbeafe; --border: #cbd5e1; --text: #0f172a; --muted: #475569;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "Segoe UI", system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); }}
    .app-shell {{ display: grid; grid-template-columns: 248px 1fr; min-height: 100vh; }}
    .sidebar {{ background: #0f172a; color: #f8fafc; padding: 18px 14px; display: flex; flex-direction: column; justify-content: space-between; }}
    .brand-title {{ font-size: 20px; font-weight: 800; letter-spacing: 0.5px; color: #93c5fd; }}
    .brand-sub {{ font-size: 11px; color: #cbd5e1; margin-bottom: 18px; }}
    .nav-menu {{ display: flex; flex-direction: column; gap: 4px; }}
    .nav-link {{ display: flex; align-items: center; gap: 9px; padding: 8px 10px; border-radius: 6px; color: #e2e8f0; text-decoration: none; font-size: 13px; }}
    .nav-link:hover {{ background: #1e293b; }}
    .nav-link.active {{ background: #1d4ed8; color: #ffffff; font-weight: 600; }}
    .nav-num {{ font-size: 10px; color: #93c5fd; width: 18px; }}
    .sidebar-footer {{ margin-top: 20px; padding-top: 12px; border-top: 1px solid #334155; font-size: 11px; color: #cbd5e1; }}
    .legend-item {{ display: flex; align-items: center; gap: 6px; margin-top: 4px; }}
    .dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; }}
    .main-area {{ padding: 20px 26px 40px; max-width: 1320px; width: 100%; }}
    .page-header {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 14px; margin-bottom: 18px; flex-wrap: wrap; }}
    .breadcrumb {{ font-size: 11.5px; color: var(--muted); margin-bottom: 4px; }}
    .page-header h1 {{ margin: 0; font-size: 22px; color: var(--primary); display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .subtitle {{ margin: 4px 0 0; font-size: 13px; color: var(--muted); }}
    .header-meta {{ display: flex; gap: 8px; flex-wrap: wrap; }}
    .pill {{ background: var(--secondary); color: var(--primary); padding: 4px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 600; }}
    .badge {{ padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; vertical-align: middle; }}
    .metric-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 18px; }}
    .card, .metric-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 2px rgba(15,23,42,0.04); margin-bottom: 16px; }}
    .metric-card {{ margin-bottom: 0; }}
    .tone-success {{ border-top: 3px solid #16a34a; }}
    .tone-warning {{ border-top: 3px solid #d97706; }}
    .tone-danger {{ border-top: 3px solid #dc2626; }}
    .tone-info {{ border-top: 3px solid #2563eb; }}
    .metric-label {{ font-size: 11.5px; color: var(--muted); font-weight: 600; display: flex; justify-content: space-between; gap: 6px; }}
    .metric-tag {{ font-size: 10px; background: #e2e8f0; color: #334155; padding: 1px 6px; border-radius: 4px; }}
    .metric-value {{ font-size: 21px; font-weight: 700; margin-top: 6px; color: var(--text); }}
    .metric-sub {{ font-size: 11px; color: var(--muted); margin-top: 4px; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(390px, 1fr)); gap: 16px; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }}
    .filter-bar {{ background: #ffffff; border: 1px solid var(--border); border-radius: 8px; padding: 12px 14px; display: flex; gap: 12px; flex-wrap: wrap; align-items: flex-end; margin-bottom: 16px; }}
    .filter-field {{ display: flex; flex-direction: column; gap: 4px; font-size: 12px; font-weight: 600; color: var(--muted); }}
    .filter-field select, .filter-field input {{ padding: 6px 9px; border: 1px solid var(--border); border-radius: 5px; font-size: 13px; color: var(--text); background: #fff; min-width: 140px; }}
    .btn-primary {{ background: var(--primary); color: #ffffff; border: none; border-radius: 6px; padding: 8px 14px; font-size: 13px; font-weight: 600; cursor: pointer; text-decoration: none; display: inline-block; }}
    .btn-primary:hover {{ background: var(--accent); }}
    .btn-secondary {{ background: var(--secondary); color: var(--primary); border: 1px solid #93c5fd; border-radius: 6px; padding: 7px 12px; font-size: 12.5px; font-weight: 600; text-decoration: none; display: inline-block; margin-right: 6px; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
    th {{ background: #f1f5f9; color: #1e293b; text-align: left; padding: 8px 9px; border-bottom: 2px solid var(--border); white-space: nowrap; }}
    td {{ padding: 7px 9px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }}
    .table-note {{ font-size: 11px; color: var(--muted); margin-top: 6px; }}
    .alert {{ padding: 11px 14px; border-radius: 6px; margin-bottom: 14px; font-size: 13px; }}
    .alert p {{ margin: 4px 0 0; }}
    .chart-svg {{ border: 1px solid #e2e8f0; border-radius: 6px; background: #fff; }}
    .empty-chart {{ padding: 24px; text-align: center; color: var(--muted); background: #f8fafc; border: 1px dashed var(--border); border-radius: 6px; }}
    h2 {{ margin: 0 0 10px; font-size: 16px; color: var(--primary); }}
    h3 {{ margin: 10px 0 6px; font-size: 14px; color: #1e293b; }}
    @media (max-width: 860px) {{
      .app-shell {{ grid-template-columns: 1fr; }}
      .sidebar {{ padding: 12px; }}
      .nav-menu {{ flex-direction: row; flex-wrap: wrap; }}
    }}
  </style>
</head>
<body>
  <div class="app-shell">
    {sidebar}
    <main class="main-area">
      {header}
      {body_html}
    </main>
  </div>
</body>
</html>
"""
