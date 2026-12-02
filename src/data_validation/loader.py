"""Dataset loading module for Phase 5 validation and cleaning."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

CORE_DATASETS: Tuple[str, ...] = (
    "machines",
    "materials",
    "processes",
    "tools",
    "products",
    "orders",
    "operations",
    "operation_precedence",
    "operation_machine_compatibility",
    "observations",
    "machine_events",
)

OPTIONAL_SCHEDULE_DATASETS: Tuple[str, ...] = (
    "schedules",
    "schedule_operations",
    "simulation_runs",
    "experiment_results",
)


class DataLoadError(RuntimeError):
    """Raised when expected dataset files or required headers are missing/unreadable."""


def load_schemas(schema_dir: Path) -> Dict[str, Dict[str, Any]]:
    """Load JSON Schema specifications from schema_dir."""
    schemas: Dict[str, Dict[str, Any]] = {}
    for name in (*CORE_DATASETS, *OPTIONAL_SCHEDULE_DATASETS):
        schema_path = schema_dir / f"{name}_schema.json"
        if schema_path.exists():
            with schema_path.open("r", encoding="utf-8") as handle:
                schemas[name] = json.load(handle)
    return schemas


def load_datasets(
    input_dir: Path,
    schema_dir: Path,
    include_optional_schedules: bool = True,
) -> Tuple[Dict[str, List[Dict[str, str]]], Dict[str, Dict[str, Any]], Dict[str, Any]]:
    """Load raw CSV datasets as string dictionaries without mutating source files.

    Raises:
        DataLoadError: If input_dir is missing, a required CSV is missing,
            or required columns from the schema are absent.
    """
    if not input_dir.exists():
        raise DataLoadError(f"Input dataset directory does not exist: {input_dir}")

    schemas = load_schemas(schema_dir)
    raw_datasets: Dict[str, List[Dict[str, str]]] = {}
    source_metadata: Dict[str, Any] = {
        "input_dir": str(input_dir),
        "files_loaded": {},
    }

    for name in CORE_DATASETS:
        csv_path = input_dir / f"{name}.csv"
        if not csv_path.exists():
            raise DataLoadError(f"Missing required dataset file: {csv_path}")
        raw_datasets[name] = _read_csv_with_header_check(name, csv_path, schemas.get(name))
        source_metadata["files_loaded"][name] = str(csv_path)

    if include_optional_schedules:
        for name in OPTIONAL_SCHEDULE_DATASETS:
            csv_path = input_dir / f"{name}.csv"
            if csv_path.exists():
                raw_datasets[name] = _read_csv_with_header_check(name, csv_path, schemas.get(name))
                source_metadata["files_loaded"][name] = str(csv_path)

    return raw_datasets, schemas, source_metadata


def _read_csv_with_header_check(
    name: str,
    csv_path: Path,
    schema: Optional[Dict[str, Any]],
) -> List[Dict[str, str]]:
    try:
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise DataLoadError(f"[{name}] CSV file has no header row: {csv_path}")
            headers = list(reader.fieldnames)
            if schema is not None:
                required = schema.get("required", [])
                missing_headers = [col for col in required if col not in headers]
                if missing_headers:
                    raise DataLoadError(
                        f"[{name}] Missing required columns {missing_headers} in {csv_path}"
                    )
            rows = [dict(row) for row in reader]
    except UnicodeDecodeError as exc:
        raise DataLoadError(f"[{name}] Failed to decode UTF-8 file {csv_path}: {exc}") from exc
    return rows
