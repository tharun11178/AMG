"""CSV export and dataset provenance manifest writer."""

import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

from src.data_generation.config import GeneratorConfig
from src.data_generation.validation import DATASET_TO_SCHEMA_FILE, ValidationReport


def _ordered_columns(name: str, rows: List[Dict[str, Any]], schema_dir: Path) -> List[str]:
    """Use exact column order from Phase 3 JSON Schema."""
    schema_path = schema_dir / DATASET_TO_SCHEMA_FILE[name]
    if schema_path.exists():
        with schema_path.open("r", encoding="utf-8") as handle:
            schema = json.load(handle)
        return list(schema.get("properties", {}).keys())
    return list(rows[0].keys()) if rows else []


def export_datasets_to_csv(
    datasets: Dict[str, List[Dict[str, Any]]],
    config: GeneratorConfig,
    validation_report: ValidationReport,
) -> Dict[str, Path]:
    """Export validated synthetic datasets, manifest, and validation report to disk."""
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    schema_dir = Path(config.schema_dir)

    exported_paths: Dict[str, Path] = {}
    for name, rows in datasets.items():
        csv_path = output_dir / f"{name}.csv"
        fieldnames = _ordered_columns(name, rows, schema_dir)
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        exported_paths[name] = csv_path

    config_json = json.dumps(config.to_dict(), sort_keys=True)
    config_hash = hashlib.sha256(config_json.encode("utf-8")).hexdigest()

    manifest = {
        "dataset_version": config.dataset_version,
        "generator_version": "0.1.0-phase4",
        "schema_version": "1.0.0",
        "random_seed": config.random_seed,
        "creation_date_utc": datetime.now(timezone.utc).isoformat(),
        "configuration": config.to_dict(),
        "configuration_hash": f"sha256:{config_hash}",
        "data_provenance": "synthetic",
        "row_counts": validation_report.row_counts,
    }
    manifest_path = output_dir / "dataset_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    exported_paths["dataset_manifest"] = manifest_path

    report_path = output_dir / "validation_report.json"
    report_path.write_text(json.dumps(validation_report.to_dict(), indent=2), encoding="utf-8")
    exported_paths["validation_report"] = report_path

    return exported_paths
