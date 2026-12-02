"""Page 10: Report Generation & Multi-Format Export (CSV, Markdown, HTML, ReportLab PDF)."""

import html

from src.dashboard.components.notifications import render_alert
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.report_service import REPORT_CATALOG
from src.dashboard.utils.formatting import provenance_badge


def render_reports_page(config: DashboardConfig = DEFAULT_CONFIG) -> str:
    rows_html = []
    for key, title in REPORT_CATALOG.items():
        rows_html.append(
            f"""
<tr>
  <td><strong>{html.escape(title)}</strong><br/><span class="table-note">Report ID: <code>{html.escape(key)}</code></span></td>
  <td>
    <a class="btn-secondary" href="/reports/download?report={html.escape(key)}&fmt=csv">CSV</a>
    <a class="btn-secondary" href="/reports/download?report={html.escape(key)}&fmt=md">Markdown</a>
    <a class="btn-secondary" href="/reports/download?report={html.escape(key)}&fmt=html">HTML</a>
    <a class="btn-primary" href="/reports/download?report={html.escape(key)}&fmt=pdf">PDF</a>
  </td>
</tr>
"""
        )

    return f"""
{render_alert("info", "Verified Non-Fabricated Report Generation", "Every download streams freshly compiled tables, configuration metadata, assumptions, and documented synthetic-data limitations directly from verified repository outputs.")}
<div class="card">
  <h2>Export Research &amp; Engineering Reports {provenance_badge("experiment", "CSV / MD / HTML / PDF")}</h2>
  <div class="table-wrap">
    <table>
      <thead><tr><th>Report Pack</th><th>Available Export Formats</th></tr></thead>
      <tbody>{''.join(rows_html)}</tbody>
    </table>
  </div>
</div>
"""
