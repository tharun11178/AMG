"""Report generation & safe multi-format export (CSV, Markdown, HTML, ReportLab PDF)."""

import csv
from datetime import datetime, timezone
import html
import io
from pathlib import Path
from typing import Any, Dict, List, Sequence

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.experiment_service import get_research_experiments_overview
from src.dashboard.services.factory_service import get_factory_overview
from src.dashboard.services.ml_service import get_ml_metadata_and_defaults
from src.dashboard.services.optimization_service import get_nsga2_analysis
from src.dashboard.services.scheduling_service import get_scheduling_overview

REPORT_CATALOG: Dict[str, str] = {
    "factory_summary": "Factory Overview & Entity Capacities",
    "ml_evaluation": "ML Model Evaluation & Selected Predictors",
    "scheduling_comparison": "Baseline (FCFS/SPT/EDD/Priority) & GA Comparison",
    "pareto_analysis": "NSGA-II Multi-Objective Pareto Solutions",
    "disruption_impact": "Disruption Simulation Impact Scenarios",
    "rescheduling_comparison": "Full vs Graph-Guided Selective Rescheduling",
    "final_research_summary": "Consolidated Phase 15 Research & Hypothesis Report",
}


def build_report_payload(report_key: str, config: DashboardConfig = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Assemble verified tables, provenance metadata, assumptions, & limitations for export."""
    if report_key not in REPORT_CATALOG:
        return {"ok": False, "error": f"Unknown report type: {report_key}"}

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    exp = get_research_experiments_overview(config)
    common_meta = {
        "project": "AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing",
        "report_key": report_key,
        "report_title": REPORT_CATALOG[report_key],
        "dataset_version": config.dataset_version,
        "generated_at_utc": ts,
        "assumptions": [
            "Synthetic Flexible Job Shop (4 machines M01-M04, 5 orders O001-O005, 25 operations).",
            "ML regression targets use Phase 10 selected LinearRegression models calibrated on V1 (n=150).",
            "Operation reassignment incurs full destination ML duration; preemption assumes PREEMPTIVE_RESUME unless specified.",
        ],
        "limitations": [
            "Synthetic benchmark scale limits statistical generalization to noisy high-volume industrial plants.",
            "No reliable V1 quality defect classifier cleared Phase 10 acceptance thresholds (only 6 defect rows in V1).",
            "V1 order due windows create 0.0 tardiness across optimized & recovered runs, narrowing tardiness discrimination.",
        ],
    }

    rows: List[Dict[str, Any]] = []
    summary_lines: List[str] = []

    if report_key == "factory_summary":
        fov = get_factory_overview(config)
        rows = fov.get("machines", []) if fov["ok"] else []
        k = fov.get("kpis", {})
        summary_lines = [
            f"Total Machines: {k.get('total_machines')} | Orders: {k.get('total_orders')} | Operations: {k.get('total_operations')}",
            f"Best GA Makespan: {k.get('current_schedule_makespan')} min | Utilization: {k.get('machine_utilization_pct')}%",
        ]
    elif report_key == "ml_evaluation":
        ml = get_ml_metadata_and_defaults(config)
        ev = (ml.get("evaluation_report") or {}).get("evaluations", {})
        for tgt, models_map in sorted(ev.items()):
            for m_name, details in sorted(models_map.items()):
                test_m = (details.get("splits") or {}).get("test", {})
                rows.append({"target": tgt, "model": m_name, **{k: v for k, v in test_m.items() if k != "mape_note"}})
        summary_lines = [
            "Selected Regressors: linear_regression for processing_time, cost, energy.",
            "Quality Classification Status: No reliable model selected on imbalanced V1 dataset.",
        ]
    elif report_key == "scheduling_comparison":
        rows = exp.get("scheduling_optimization_rows", [])
        summary_lines = ["Aligned comparison under ml_selected_linear_regression estimator (v1)."]
    elif report_key == "pareto_analysis":
        ns = get_nsga2_analysis(config)
        rows = ns.get("solutions", []) if ns["ok"] else []
        summary_lines = [ns.get("tradeoff_disclaimer", "Multi-objective Pareto trade-offs across makespan, cost, & energy.")]
    elif report_key == "disruption_impact":
        rows = exp.get("disruption_rows", [])
        summary_lines = ["Phase 13 simulated disruption impact metrics across EXP01-EXP06."]
    elif report_key == "rescheduling_comparison":
        rows = exp.get("all_pairwise", [])
        hyp = exp.get("hypothesis", {})
        summary_lines = [f"Hypothesis Verdict: {hyp.get('verdict')} — {hyp.get('rationale')}"]
    elif report_key == "final_research_summary":
        rows = exp.get("all_pairwise", [])
        hyp = exp.get("hypothesis", {})
        summary_lines = [
            f"Research Question: {hyp.get('research_question')}",
            f"Verdict: {hyp.get('verdict')}",
            f"Rationale: {hyp.get('rationale')}",
        ]
        for crit in hyp.get("criteria", []):
            summary_lines.append(f"- {crit['dimension']}: {crit['outcome']} ({crit['evidence']})")

    if not rows and not summary_lines:
        return {"ok": False, "error": f"No verified data available to build {report_key}."}

    return {"ok": True, "metadata": common_meta, "summary_lines": summary_lines, "rows": rows}


def export_report_bytes(
    report_key: str,
    fmt: str,
    config: DashboardConfig = DEFAULT_CONFIG,
    save_copy: bool = False,
) -> Dict[str, Any]:
    """Generate clean CSV, Markdown, HTML, or ReportLab PDF payload bytes."""
    payload = build_report_payload(report_key, config)
    if not payload["ok"]:
        return payload

    meta = payload["metadata"]
    rows: List[Dict[str, Any]] = payload["rows"]
    summary_lines: List[str] = payload["summary_lines"]
    fmt = fmt.lower().strip()
    ext = fmt if fmt in ("csv", "md", "html", "pdf") else "txt"
    filename = f"amgdm_{report_key}_{meta['dataset_version']}.{ext}"

    if fmt == "csv":
        buf = io.StringIO()
        if rows:
            fieldnames = list(rows[0].keys())
            writer = csv.DictWriter(buf, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        else:
            writer = csv.writer(buf)
            writer.writerow(["summary"])
            for line in summary_lines:
                writer.writerow([line])
        content = buf.getvalue().encode("utf-8")
        media = "text/csv"

    elif fmt == "md":
        lines = [
            f"# {meta['report_title']}",
            f"- **Project**: {meta['project']}",
            f"- **Dataset**: `{meta['dataset_version']}` | **Generated**: `{meta['generated_at_utc']}`",
            "",
            "## Summary Findings",
            *[f"- {s}" for s in summary_lines],
            "",
        ]
        if rows:
            cols = list(rows[0].keys())[:10]
            lines.append("| " + " | ".join(cols) + " |")
            lines.append("|" + "|".join("---" for _ in cols) + "|")
            for r in rows[:40]:
                lines.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
        lines.extend(["", "## Assumptions", *[f"- {a}" for a in meta["assumptions"]], "", "## Limitations", *[f"- {l}" for l in meta["limitations"]]])
        content = "\n".join(lines).encode("utf-8")
        media = "text/markdown"

    elif fmt == "html":
        cols = list(rows[0].keys())[:10] if rows else []
        tbl_html = ""
        if cols:
            th = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
            trs = "".join(
                "<tr>" + "".join(f"<td>{html.escape(str(r.get(c, '')))}</td>" for c in cols) + "</tr>"
                for r in rows[:50]
            )
            tbl_html = f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>"
        doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(meta['report_title'])}</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:32px;color:#0f172a;}}table{{border-collapse:collapse;width:100%;margin-top:16px;font-size:12px;}}th,td{{border:1px solid #cbd5e1;padding:6px 8px;text-align:left;}}th{{background:#1e3a8a;color:#fff;}}</style></head>
<body><h1>{html.escape(meta['report_title'])}</h1>
<p><strong>Project:</strong> {html.escape(meta['project'])} | <strong>Dataset:</strong> {html.escape(meta['dataset_version'])} | <strong>Generated:</strong> {html.escape(meta['generated_at_utc'])}</p>
<h2>Findings</h2><ul>{''.join(f'<li>{html.escape(s)}</li>' for s in summary_lines)}</ul>
{tbl_html}
<h2>Assumptions</h2><ul>{''.join(f'<li>{html.escape(a)}</li>' for a in meta['assumptions'])}</ul>
<h2>Limitations</h2><ul>{''.join(f'<li>{html.escape(l)}</li>' for l in meta['limitations'])}</ul>
</body></html>"""
        content = doc.encode("utf-8")
        media = "text/html"

    elif fmt == "pdf":
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        story = [
            Paragraph(html.escape(meta["report_title"]), styles["Title"]),
            Paragraph(f"{html.escape(meta['project'])} | Dataset: {meta['dataset_version']} | {meta['generated_at_utc']}", styles["Normal"]),
            Spacer(1, 10),
            Paragraph("<b>Summary Findings</b>", styles["Heading2"]),
        ]
        for s in summary_lines:
            story.append(Paragraph(html.escape(s), styles["Normal"]))
        story.append(Spacer(1, 10))
        if rows:
            cols = list(rows[0].keys())[:7]
            tdata = [cols] + [[str(r.get(c, ""))[:18] for c in cols] for r in rows[:25]]
            tbl = Table(tdata, repeatRows=1)
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ]
                )
            )
            story.append(tbl)
            story.append(Spacer(1, 10))
        story.append(Paragraph("<b>Assumptions &amp; Limitations</b>", styles["Heading2"]))
        for item in (*meta["assumptions"], *meta["limitations"]):
            story.append(Paragraph(f"- {html.escape(item)}", styles["Normal"]))
        doc.build(story)
        content = buf.getvalue()
        media = "application/pdf"
    else:
        return {"ok": False, "error": f"Unsupported export format: {fmt}"}

    if save_copy:
        out_dir = config.dashboard_export_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / filename).write_bytes(content)

    return {"ok": True, "filename": filename, "media_type": media, "content": content}
