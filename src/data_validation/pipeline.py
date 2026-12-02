"""Orchestrated 13-stage Phase 5 Data Cleaning and Validation Pipeline."""

import argparse
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.data_validation.anomaly_detection import detect_anomalies
from src.data_validation.cleaning import clean_datasets
from src.data_validation.duplicate_detection import detect_duplicates
from src.data_validation.loader import load_datasets
from src.data_validation.manufacturing_validation import validate_manufacturing_logic
from src.data_validation.missing_values import detect_missing_values
from src.data_validation.profiling import profile_datasets
from src.data_validation.range_validation import validate_ranges
from src.data_validation.referential_integrity import validate_referential_integrity
from src.data_validation.reporting import write_quality_reports
from src.data_validation.type_validation import validate_types


class PipelineValidationError(RuntimeError):
    """Raised when cleaned datasets fail strict Phase 5 revalidation."""


@dataclass(frozen=True)
class PipelineConfig:
    """Configuration for the Phase 5 validation and cleaning pipeline."""

    dataset_version: str = "v1"
    input_dir: Optional[Path] = None
    output_dir: Optional[Path] = None
    report_dir: Path = Path("data/reports")
    schema_dir: Path = Path("data/schemas")
    min_ops_per_order: int = 4
    max_ops_per_order: int = 8
    z_threshold: float = 3.0
    strict: bool = True

    @property
    def resolved_input_dir(self) -> Path:
        return self.input_dir if self.input_dir is not None else Path("data/synthetic") / self.dataset_version

    @property
    def resolved_output_dir(self) -> Path:
        return self.output_dir if self.output_dir is not None else Path("data/processed") / self.dataset_version


def _export_cleaned_csvs(
    cleaned_datasets: Dict[str, List[Dict[str, Any]]],
    schemas: Dict[str, Dict[str, Any]],
    output_dir: Path,
) -> Dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    exported: Dict[str, Path] = {}
    for name, rows in cleaned_datasets.items():
        csv_path = output_dir / f"{name}.csv"
        if name in schemas:
            fieldnames = list(schemas[name].get("properties", {}).keys())
        elif rows:
            fieldnames = list(rows[0].keys())
        else:
            fieldnames = []

        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        exported[name] = csv_path
    return exported


def run_validation_and_cleaning_pipeline(
    config: PipelineConfig,
    export_outputs: bool = True,
) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, Any]]:
    """Execute all 13 stages of the Phase 5 Data Cleaning & Validation Pipeline."""
    # 1. Load data (never mutating input_dir)
    raw_datasets, schemas, source_metadata = load_datasets(
        input_dir=config.resolved_input_dir,
        schema_dir=config.schema_dir,
    )

    # 2. Profile raw data
    profiling_report = profile_datasets(raw_datasets, schemas)

    # 3. Detect missing values
    missing_report = detect_missing_values(raw_datasets, schemas)

    # 4. Detect duplicates on raw data
    duplicate_report = detect_duplicates(raw_datasets)

    # 5. Validate types & parse safely
    typed_datasets, type_report = validate_types(raw_datasets, schemas)

    # 6. Validate ranges
    range_report = validate_ranges(typed_datasets, schemas)

    # 7. Validate foreign keys (referential integrity)
    fk_report = validate_referential_integrity(typed_datasets)

    # 8. Validate manufacturing logic
    mfg_report = validate_manufacturing_logic(
        typed_datasets,
        min_ops_per_order=config.min_ops_per_order,
        max_ops_per_order=config.max_ops_per_order,
    )

    # 9. Detect statistical & domain anomalies (flagged, never deleted)
    anomaly_report = detect_anomalies(typed_datasets, z_threshold=config.z_threshold)

    # 10. Apply approved, logged cleaning rules
    cleaned_datasets, cleaning_summary = clean_datasets(typed_datasets, duplicate_report)

    # 11. Revalidate cleaned datasets
    post_missing = detect_missing_values(cleaned_datasets, schemas)
    post_dups = detect_duplicates(cleaned_datasets)
    post_ranges = validate_ranges(cleaned_datasets, schemas)
    post_fk = validate_referential_integrity(cleaned_datasets)
    post_mfg = validate_manufacturing_logic(
        cleaned_datasets,
        min_ops_per_order=config.min_ops_per_order,
        max_ops_per_order=config.max_ops_per_order,
    )

    revalidation_passed = (
        not post_missing["has_required_missing_errors"]
        and not post_dups["has_duplicates"]
        and type_report["is_valid"]
        and post_ranges["is_valid"]
        and post_fk["is_valid"]
        and post_mfg["is_valid"]
    )

    validation_report = {
        "dataset_version": config.dataset_version,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "source_metadata": source_metadata,
        "pre_cleaning": {
            "type_validation": type_report,
            "range_validation": range_report,
            "missing_required_errors": missing_report["required_missing_error_count"],
            "duplicate_issues": duplicate_report["total_duplicate_issues"],
            "invalid_fks": fk_report["invalid_fk_count"],
            "manufacturing_issues": mfg_report["issue_count"],
        },
        "post_cleaning": {
            "missing_required_errors": post_missing["required_missing_error_count"],
            "duplicate_issues": post_dups["total_duplicate_issues"],
            "type_errors": type_report["error_count"],
            "range_violations": post_ranges["violation_count"],
            "invalid_fks": post_fk["invalid_fk_count"],
            "manufacturing_issues": post_mfg["issue_count"],
        },
        "revalidation_passed": revalidation_passed,
        "cleaned_row_counts": {k: len(v) for k, v in cleaned_datasets.items()},
    }

    all_reports: Dict[str, Any] = {
        "profiling_report": profiling_report,
        "validation_report": validation_report,
        "missing_value_report": missing_report,
        "duplicate_report": duplicate_report,
        "referential_integrity_report": fk_report,
        "manufacturing_logic_report": mfg_report,
        "anomaly_report": anomaly_report,
        "cleaning_summary": cleaning_summary,
    }

    if export_outputs:
        # Always write diagnostic reports so errors/anomalies are inspectable
        write_quality_reports(config.report_dir, config.dataset_version, all_reports)
        if revalidation_passed:
            _export_cleaned_csvs(cleaned_datasets, schemas, config.resolved_output_dir)
        elif config.strict:
            raise PipelineValidationError(
                f"Cleaned dataset failed revalidation. Inspect reports in {config.report_dir}."
            )
    elif config.strict and not revalidation_passed:
        raise PipelineValidationError("Cleaned dataset failed strict revalidation.")

    return cleaned_datasets, all_reports


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AMG-DM Phase 5 Data Cleaning & Validation Pipeline.")
    parser.add_argument("--version", default="v1", help="Dataset version folder under data/synthetic/.")
    args = parser.parse_args()

    cfg = PipelineConfig(dataset_version=args.version)
    cleaned, reports = run_validation_and_cleaning_pipeline(cfg, export_outputs=True)
    val = reports["validation_report"]
    print(f"Phase 5 pipeline completed for '{cfg.dataset_version}'")
    print(f"Revalidation passed={val['revalidation_passed']}; cleaned_rows={val['cleaned_row_counts']}")
    print(f"Anomalies flagged={reports['anomaly_report']['total_flagged_anomalies']}; cleaning_actions={reports['cleaning_summary']['total_cleaning_actions']}")


if __name__ == "__main__":
    main()
