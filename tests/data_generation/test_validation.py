"""Tests for automated Phase 4 data validation rules and failure detection."""

import copy

from src.data_generation.config import get_preset_config
from src.data_generation.generator import generate_all_datasets
from src.data_generation.validation import validate_datasets


def test_valid_v1_passes_all_checks() -> None:
    cfg = get_preset_config("v1", random_seed=42)
    datasets = generate_all_datasets(cfg)
    report = validate_datasets(datasets, cfg)
    assert report.is_valid is True
    assert report.errors == []
    assert "precedence_dag_acyclicity" in report.checks_run
    assert "fjsp_machine_compatibility" in report.checks_run


def test_detects_precedence_cycle() -> None:
    cfg = get_preset_config("v1", random_seed=42)
    datasets = copy.deepcopy(generate_all_datasets(cfg))
    # Inject a cycle into O001: O001-05 -> O001-01
    datasets["operation_precedence"].append(
        {"predecessor_operation_id": "O001-05", "successor_operation_id": "O001-01"}
    )
    report = validate_datasets(datasets, cfg)
    assert report.is_valid is False
    assert any("cycle" in err.lower() for err in report.errors)


def test_detects_broken_foreign_key() -> None:
    cfg = get_preset_config("v1", random_seed=42)
    datasets = copy.deepcopy(generate_all_datasets(cfg))
    datasets["orders"][0]["product_id"] = "PRD999"
    report = validate_datasets(datasets, cfg)
    assert report.is_valid is False
    assert any("product_id" in err for err in report.errors)


def test_detects_incompatible_machine_assignment() -> None:
    cfg = get_preset_config("v1", random_seed=42)
    datasets = copy.deepcopy(generate_all_datasets(cfg))
    # Force an incompatible Turning operation (O001-02) onto Drilling machine M03
    for row in datasets["operation_machine_compatibility"]:
        if row["operation_id"] == "O001-02" and row["machine_id"] == "M03":
            row["compatible"] = True
            row["compatibility_score"] = 0.80
            row["capability_level"] = 1
            break
    report = validate_datasets(datasets, cfg)
    assert report.is_valid is False
    assert any("Incompatible capability" in err for err in report.errors)


def test_detects_invalid_due_date_and_negative_target() -> None:
    cfg = get_preset_config("v1", random_seed=42)
    datasets = copy.deepcopy(generate_all_datasets(cfg))
    datasets["orders"][0]["release_time"] = 50.0
    datasets["orders"][0]["due_time"] = 10.0
    datasets["observations"][0]["processing_time"] = 0.0
    report = validate_datasets(datasets, cfg)
    assert report.is_valid is False
    assert any("due_time < release_time" in err for err in report.errors)
    assert any("processing_time <= 0" in err for err in report.errors)


def test_detects_operation_without_compatible_machine() -> None:
    cfg = get_preset_config("v1", random_seed=42)
    datasets = copy.deepcopy(generate_all_datasets(cfg))
    for row in datasets["operation_machine_compatibility"]:
        if row["operation_id"] == "O001-02":
            row["compatible"] = False
            row["compatibility_score"] = 0.0
            row["capability_level"] = 0
    report = validate_datasets(datasets, cfg)
    assert report.is_valid is False
    assert any("Operations without compatible machine" in err for err in report.errors)
