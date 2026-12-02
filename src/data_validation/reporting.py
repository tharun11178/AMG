"""Quality report writer generating JSON and Markdown reports under data/reports/."""

import json
from pathlib import Path
from typing import Any, Dict


def write_quality_reports(
    report_dir: Path,
    dataset_version: str,
    reports: Dict[str, Any],
) -> Dict[str, Path]:
    """Write machine-readable JSON reports and a Markdown quality summary."""
    report_dir.mkdir(parents=True, exist_ok=True)
    written: Dict[str, Path] = {}

    file_map = {
        "profiling_report": "profiling_report.json",
        "validation_report": "validation_report.json",
        "missing_value_report": "missing_value_report.json",
        "duplicate_report": "duplicate_report.json",
        "referential_integrity_report": "referential_integrity_report.json",
        "manufacturing_logic_report": "manufacturing_logic_report.json",
        "anomaly_report": "anomaly_report.json",
        "cleaning_summary": "cleaning_summary.json",
    }

    for key, filename in file_map.items():
        if key in reports:
            out_path = report_dir / filename
            out_path.write_text(json.dumps(reports[key], indent=2), encoding="utf-8")
            written[key] = out_path

    md_path = report_dir / "quality_summary.md"
    md_path.write_text(_build_markdown_summary(dataset_version, reports), encoding="utf-8")
    written["quality_summary_md"] = md_path
    return written


def _build_markdown_summary(dataset_version: str, reports: Dict[str, Any]) -> str:
    val = reports.get("validation_report", {})
    prof = reports.get("profiling_report", {})
    miss = reports.get("missing_value_report", {})
    dups = reports.get("duplicate_report", {})
    fk = reports.get("referential_integrity_report", {})
    mfg = reports.get("manufacturing_logic_report", {})
    anom = reports.get("anomaly_report", {})
    clean = reports.get("cleaning_summary", {})

    lines = [
        f"# AMG-DM Phase 5 Data Quality Summary (`{dataset_version}`)",
        "",
        f"- **Final Revalidation Passed:** `{val.get('revalidation_passed')}`",
        f"- **Required Missing Value Errors:** `{miss.get('required_missing_error_count', 0)}` (Legitimate Nulls: `{sum(t.get('legitimate_nulls', 0) for t in miss.get('summary_by_table', {}).values())}`)",
        f"- **Duplicate Issues Detected:** `{dups.get('total_duplicate_issues', 0)}`",
        f"- **Invalid Foreign Keys:** `{fk.get('invalid_fk_count', 0)}`",
        f"- **Manufacturing Logic Issues:** `{mfg.get('issue_count', 0)}`",
        f"- **Flagged Anomalies:** `{anom.get('total_flagged_anomalies', 0)}` (`{anom.get('counts_by_classification', {})}`)",
        f"- **Cleaning Actions Applied:** `{clean.get('total_cleaning_actions', 0)}`",
        "",
        "## Dataset Profiling Overview",
        "",
        "| Dataset | Rows | Columns | Complete Row Duplicates |",
        "|---|---:|---:|---:|",
    ]
    for name, info in prof.items():
        lines.append(
            f"| `{name}` | {info.get('num_rows', 0)} | {info.get('num_columns', 0)} | {info.get('duplicate_complete_rows', 0)} |"
        )
    lines.append("")
    return "\n".join(lines)
