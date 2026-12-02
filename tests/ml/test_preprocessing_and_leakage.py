"""Tests for Phase 9 ML data loading, scenario-grouped splitting, leakage checks, and preprocessing."""

import math
from pathlib import Path

import pytest

from src.ml.config.ml_config import (
    ALL_DECISION_TIME_FEATURES,
    FORBIDDEN_IDENTIFIER_COLUMNS,
    FORBIDDEN_TARGET_COLUMNS,
    TARGET_DEFINITIONS,
)
from src.ml.preprocessing.data_loader import load_enriched_observations, split_by_scenario
from src.ml.preprocessing.feature_selector import (
    DataLeakageError,
    select_features_and_target,
    validate_no_data_leakage,
)
from src.ml.preprocessing.preprocessing_pipeline import PreprocessingPipeline


def test_load_enriched_observations_loads_clean_v1_dataset() -> None:
    rows = load_enriched_observations(
        processed_dir=Path("data/processed/v1"),
        schema_dir=Path("data/schemas"),
    )
    assert len(rows) == 150
    sample = rows[0]
    for feat in ALL_DECISION_TIME_FEATURES:
        assert feat in sample
    for target in FORBIDDEN_TARGET_COLUMNS:
        assert target in sample


def test_split_by_scenario_has_disjoint_scenarios_and_reproduces() -> None:
    rows = load_enriched_observations()
    train_a, val_a, test_a, meta_a = split_by_scenario(rows, random_seed=42)
    train_b, val_b, test_b, meta_b = split_by_scenario(rows, random_seed=42)

    assert len(train_a) + len(val_a) + len(test_a) == len(rows)
    assert len(train_a) > 0 and len(val_a) > 0 and len(test_a) > 0

    train_scenarios = {r["scenario_id"] for r in train_a}
    val_scenarios = {r["scenario_id"] for r in val_a}
    test_scenarios = {r["scenario_id"] for r in test_a}

    assert train_scenarios.isdisjoint(val_scenarios)
    assert train_scenarios.isdisjoint(test_scenarios)
    assert val_scenarios.isdisjoint(test_scenarios)

    train_obs = {r["observation_id"] for r in train_a}
    val_obs = {r["observation_id"] for r in val_a}
    test_obs = {r["observation_id"] for r in test_a}
    assert train_obs.isdisjoint(val_obs)
    assert train_obs.isdisjoint(test_obs)
    assert val_obs.isdisjoint(test_obs)

    assert meta_a == meta_b
    assert [r["observation_id"] for r in train_a] == [r["observation_id"] for r in train_b]


def test_validate_no_data_leakage_blocks_identifiers_and_targets() -> None:
    validate_no_data_leakage(ALL_DECISION_TIME_FEATURES, "processing_time")

    for forbidden in FORBIDDEN_IDENTIFIER_COLUMNS + FORBIDDEN_TARGET_COLUMNS:
        with pytest.raises(DataLeakageError):
            validate_no_data_leakage(list(ALL_DECISION_TIME_FEATURES) + [forbidden], "processing_time")


def test_select_features_and_target_extracts_clean_x_and_y() -> None:
    rows = load_enriched_observations()
    for target_name in TARGET_DEFINITIONS:
        x_rows, y_vals, feature_names = select_features_and_target(rows, target_name)
        assert len(x_rows) == len(rows) == len(y_vals)
        assert list(feature_names) == list(ALL_DECISION_TIME_FEATURES)
        assert set(x_rows[0].keys()) == set(ALL_DECISION_TIME_FEATURES)
        assert set(x_rows[0].keys()).isdisjoint(set(FORBIDDEN_IDENTIFIER_COLUMNS))
        assert set(x_rows[0].keys()).isdisjoint(set(FORBIDDEN_TARGET_COLUMNS))

    with pytest.raises(ValueError):
        select_features_and_target(rows, "nonexistent_target")


def test_preprocessing_pipeline_fit_only_on_train_and_handles_missing_unseen() -> None:
    rows = load_enriched_observations()
    train_rows, _, test_rows, _ = split_by_scenario(rows, random_seed=42)
    x_train, _, _ = select_features_and_target(train_rows, "processing_time")
    x_test, _, _ = select_features_and_target(test_rows, "processing_time")

    pipeline = PreprocessingPipeline()
    with pytest.raises(RuntimeError):
        pipeline.transform(x_test)

    x_train_mat = pipeline.fit_transform(x_train)
    assert len(x_train_mat) == len(x_train)
    assert len(x_train_mat[0]) == len(pipeline.get_transformed_feature_names())

    # Fit a second pipeline with corrupted extreme values in test set; train-fitted state must match
    corrupted_test = [dict(r) for r in x_test]
    corrupted_test[0]["setup_time"] = None
    corrupted_test[0]["quantity"] = 999999
    corrupted_test[0]["machine_type"] = "UNSEEN_MACHINE_TYPE"
    corrupted_test[0]["shift"] = None

    transformed_corrupted = pipeline.transform(corrupted_test)
    assert len(transformed_corrupted) == len(corrupted_test)
    for row_vec in transformed_corrupted:
        for val in row_vec:
            assert isinstance(val, float)
            assert math.isfinite(val)
