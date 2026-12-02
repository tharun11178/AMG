"""Loader for cleaned Phase 5 manufacturing datasets."""

from pathlib import Path
from typing import Any, Dict, List

from src.data_validation.loader import load_datasets
from src.data_validation.type_validation import validate_types


def load_cleaned_datasets(
    processed_dir: Path = Path("data/processed/v1"),
    schema_dir: Path = Path("data/schemas"),
) -> Dict[str, List[Dict[str, Any]]]:
    """Load and type-parse cleaned Phase 5 datasets ready for graph construction."""
    raw_datasets, schemas, _ = load_datasets(
        input_dir=processed_dir,
        schema_dir=schema_dir,
        include_optional_schedules=False,
    )
    typed_datasets, type_report = validate_types(raw_datasets, schemas)
    if not type_report["is_valid"]:
        raise ValueError(f"Cleaned dataset failed type parsing: {type_report['errors']}")
    return typed_datasets
