"""Tests for Phase 4 synthetic dataset generation, reproducibility, and CSV export."""

import csv
import json
from pathlib import Path

from src.data_generation.config import GeneratorConfig, get_preset_config
from src.data_generation.generator import generate_all_datasets, run_generation_pipeline


def test_v1_generation_counts_and_validation(tmp_path: Path) -> None:
    cfg = GeneratorConfig(
        dataset_version="v1",
        random_seed=42,
        output_dir=tmp_path / "v1",
    )
    datasets, report = run_generation_pipeline(cfg, export=True)

    assert report.is_valid is True
    assert report.errors == []
    assert len(datasets["machines"]) == 4
    assert len(datasets["products"]) == 5
    assert len(datasets["orders"]) == 5
    assert 20 <= len(datasets["operations"]) <= 40
    assert len(datasets["observations"]) == 150
    assert len(datasets["machine_events"]) == 15

    # Verify all 11 CSVs + manifest + validation report exist
    expected_csvs = [
        "machines.csv",
        "materials.csv",
        "processes.csv",
        "tools.csv",
        "products.csv",
        "orders.csv",
        "operations.csv",
        "operation_precedence.csv",
        "operation_machine_compatibility.csv",
        "observations.csv",
        "machine_events.csv",
    ]
    for filename in expected_csvs:
        csv_file = cfg.output_dir / filename
        assert csv_file.exists(), f"Missing exported file {filename}"
        with csv_file.open("r", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
            assert len(rows) == len(datasets[filename.replace(".csv", "")])

    manifest = json.loads((cfg.output_dir / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert manifest["random_seed"] == 42
    assert manifest["data_provenance"] == "synthetic"


def test_reproducibility_same_seed_and_different_seed() -> None:
    cfg_a = get_preset_config("v1", random_seed=42)
    cfg_b = get_preset_config("v1", random_seed=42)
    cfg_c = get_preset_config("v1", random_seed=100)

    data_a = generate_all_datasets(cfg_a)
    data_b = generate_all_datasets(cfg_b)
    data_c = generate_all_datasets(cfg_c)

    assert data_a == data_b
    assert data_a["observations"] != data_c["observations"]
    assert data_a["machine_events"] != data_c["machine_events"]


def test_scaled_config_with_branching_precedence(tmp_path: Path) -> None:
    cfg = GeneratorConfig(
        dataset_version="v2_mini",
        random_seed=7,
        num_machines=8,
        num_products=7,
        num_orders=12,
        num_observations=120,
        num_disruption_events=20,
        num_scenarios=10,
        allow_branching_precedence=True,
        output_dir=tmp_path / "v2_mini",
    )
    datasets, report = run_generation_pipeline(cfg, export=False)
    assert report.is_valid is True
    assert len(datasets["machines"]) == 8
    assert len(datasets["products"]) == 7
    assert len(datasets["orders"]) == 12
    assert any(
        sum(1 for e in datasets["operation_precedence"] if e["predecessor_operation_id"] == op["operation_id"]) >= 2
        for op in datasets["operations"]
    )
