"""Tests for Phase 5 dataset loading, profiling, end-to-end pipeline, and outputs."""

import csv
import json
from pathlib import Path
import shutil

import pytest

from src.data_validation.loader import DataLoadError, load_datasets
from src.data_validation.pipeline import PipelineConfig, run_validation_and_cleaning_pipeline


def test_loader_missing_file_raises_data_load_error(tmp_path: Path) -> None:
    shutil.copytree("data/synthetic/v1", tmp_path / "broken_v1")
    (tmp_path / "broken_v1" / "orders.csv").unlink()
    with pytest.raises(DataLoadError, match="Missing required dataset file"):
        load_datasets(tmp_path / "broken_v1", Path("data/schemas"))


def test_loader_missing_required_column_raises_data_load_error(tmp_path: Path) -> None:
    shutil.copytree("data/synthetic/v1", tmp_path / "bad_header")
    orders_path = tmp_path / "bad_header" / "orders.csv"
    orders_path.write_text("order_id,product_id\nO001,PRD001\n", encoding="utf-8")
    with pytest.raises(DataLoadError, match="Missing required columns"):
        load_datasets(tmp_path / "bad_header", Path("data/schemas"))


def test_end_to_end_v1_pipeline_outputs_and_source_preservation(tmp_path: Path) -> None:
    src_before = {
        p.name: p.read_bytes() for p in sorted(Path("data/synthetic/v1").glob("*.csv"))
    }
    out_dir = tmp_path / "processed_v1"
    rep_dir = tmp_path / "reports"

    cfg = PipelineConfig(
        dataset_version="v1",
        input_dir=Path("data/synthetic/v1"),
        output_dir=out_dir,
        report_dir=rep_dir,
    )
    cleaned, reports = run_validation_and_cleaning_pipeline(cfg, export_outputs=True)

    assert reports["validation_report"]["revalidation_passed"] is True
    assert reports["profiling_report"]["observations"]["num_rows"] == 150
    assert reports["profiling_report"]["orders"]["num_rows"] == 5

    # Verify all 11 cleaned CSVs exist and match row counts
    for name, rows in cleaned.items():
        csv_file = out_dir / f"{name}.csv"
        assert csv_file.exists()
        with csv_file.open("r", encoding="utf-8") as handle:
            assert len(list(csv.DictReader(handle))) == len(rows)

    # Verify all 9 report files exist
    expected_reports = [
        "profiling_report.json",
        "validation_report.json",
        "missing_value_report.json",
        "duplicate_report.json",
        "referential_integrity_report.json",
        "manufacturing_logic_report.json",
        "anomaly_report.json",
        "cleaning_summary.json",
        "quality_summary.md",
    ]
    for rname in expected_reports:
        assert (rep_dir / rname).exists(), f"Missing report {rname}"

    val_json = json.loads((rep_dir / "validation_report.json").read_text(encoding="utf-8"))
    assert val_json["revalidation_passed"] is True

    # Ensure original synthetic dataset was never overwritten or modified
    src_after = {
        p.name: p.read_bytes() for p in sorted(Path("data/synthetic/v1").glob("*.csv"))
    }
    assert src_before == src_after
