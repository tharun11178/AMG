"""Tests for Phase 9 ML training, artifact saving, reproducibility, and prediction service."""

import json
import math
from pathlib import Path

import pytest

from src.ml.config.ml_config import (
    ALL_DECISION_TIME_FEATURES,
    FORBIDDEN_IDENTIFIER_COLUMNS,
    FORBIDDEN_TARGET_COLUMNS,
    MLConfig,
)
from src.ml.prediction.base_predictor import PredictionInputError
from src.ml.prediction.prediction_service import PredictionService
from src.ml.preprocessing.data_loader import load_enriched_observations
from src.ml.training.model_registry import load_model_artifacts
from src.ml.training.training_pipeline import run_training_pipeline


def _build_valid_feature_dict() -> dict:
    rows = load_enriched_observations()
    sample = rows[0]
    return {feat: sample[feat] for feat in ALL_DECISION_TIME_FEATURES}


def test_training_pipeline_end_to_end_and_artifact_creation(tmp_path: Path) -> None:
    cfg = MLConfig(
        artifacts_dir=tmp_path / "ml_models",
        reports_dir=tmp_path / "ml_reports",
        random_seed=42,
        n_estimators=10,
        rf_max_depth=4,
    )
    report = run_training_pipeline(cfg)

    assert report["dataset_version"] == "v1"
    assert report["total_observations"] == 150
    assert (tmp_path / "ml_reports" / "training_report.json").exists()
    assert (tmp_path / "ml_reports" / "training_summary.md").exists()

    expected_models = {
        ("processing_time", "processing_time"): ("linear_regression", "random_forest"),
        ("cost", "cost"): ("linear_regression", "random_forest"),
        ("energy_kwh", "energy"): ("linear_regression", "random_forest"),
        ("quality_label", "quality"): ("logistic_regression", "random_forest"),
    }

    for (target_key, folder), model_names in expected_models.items():
        assert target_key in report["targets"]
        for m_name in model_names:
            assert m_name in report["targets"][target_key]
            model_dir = cfg.artifacts_dir / folder / m_name
            for fname in ("model.pkl", "preprocessor.pkl", "metadata.json", "feature_importance.json"):
                assert (model_dir / fname).exists()

            imp_payload = json.loads((model_dir / "feature_importance.json").read_text(encoding="utf-8"))
            assert imp_payload["native_importance"]["available"] is True
            assert len(imp_payload["native_importance"]["ranked_features"]) == len(ALL_DECISION_TIME_FEATURES)


def test_training_pipeline_is_reproducible_for_same_seed(tmp_path: Path) -> None:
    cfg_a = MLConfig(
        artifacts_dir=tmp_path / "run_a" / "models",
        reports_dir=tmp_path / "run_a" / "reports",
        random_seed=42,
        n_estimators=10,
        rf_max_depth=4,
    )
    cfg_b = MLConfig(
        artifacts_dir=tmp_path / "run_b" / "models",
        reports_dir=tmp_path / "run_b" / "reports",
        random_seed=42,
        n_estimators=10,
        rf_max_depth=4,
    )

    rep_a = run_training_pipeline(cfg_a)
    rep_b = run_training_pipeline(cfg_b)

    assert rep_a["split_metadata"] == rep_b["split_metadata"]
    for target_key in ("processing_time", "cost", "energy_kwh", "quality_label"):
        for model_name, model_data in rep_a["targets"][target_key].items():
            assert model_data["metrics"] == rep_b["targets"][target_key][model_name]["metrics"]
            assert (
                model_data["native_top_5_features"]
                == rep_b["targets"][target_key][model_name]["native_top_5_features"]
            )


def test_saved_artifacts_metadata_and_no_leakage() -> None:
    artifacts_dir = Path("artifacts/ml_models")
    bundle = load_model_artifacts(artifacts_dir, "processing_time", "random_forest")
    meta = bundle["metadata"]
    assert meta["data_provenance"] == "synthetic"
    assert meta["dataset_version"] == "v1"
    assert meta["feature_list"] == list(ALL_DECISION_TIME_FEATURES)
    assert set(meta["feature_list"]).isdisjoint(set(FORBIDDEN_IDENTIFIER_COLUMNS))
    assert set(meta["feature_list"]).isdisjoint(set(FORBIDDEN_TARGET_COLUMNS))


def test_prediction_service_serves_all_models_on_valid_unseen_input() -> None:
    sample = _build_valid_feature_dict()
    sample["quantity"] = 12
    sample["setup_time"] = 18.5
    sample["tool_condition"] = 0.72

    for reg_name, clf_name in (
        ("random_forest", "random_forest"),
        ("linear_regression", "logistic_regression"),
    ):
        service = PredictionService(
            artifacts_dir=Path("artifacts/ml_models"),
            regression_model_name=reg_name,
            classification_model_name=clf_name,
        )
        t_pred = service.predict_processing_time(sample)[0]
        c_pred = service.predict_cost(sample)[0]
        e_pred = service.predict_energy(sample)[0]
        q_pred = service.predict_quality(sample)[0]
        all_pred = service.predict_all(sample)[0]

        assert math.isfinite(t_pred["predicted_processing_time_min"]) and t_pred["predicted_processing_time_min"] > 0
        assert math.isfinite(c_pred["predicted_cost_inr"]) and c_pred["predicted_cost_inr"] >= 0
        assert math.isfinite(e_pred["predicted_energy_kwh"]) and e_pred["predicted_energy_kwh"] >= 0
        assert q_pred["predicted_quality_label"] in (0, 1)
        assert 0.0 <= q_pred["quality_risk_probability"] <= 1.0

        assert all_pred["predicted_processing_time_min"] == t_pred["predicted_processing_time_min"]
        assert all_pred["predicted_cost_inr"] == c_pred["predicted_cost_inr"]
        assert all_pred["predicted_energy_kwh"] == e_pred["predicted_energy_kwh"]
        assert all_pred["predicted_quality_label"] == q_pred["predicted_quality_label"]


def test_prediction_service_rejects_invalid_and_missing_inputs() -> None:
    service = PredictionService(artifacts_dir=Path("artifacts/ml_models"))
    valid = _build_valid_feature_dict()

    with pytest.raises(PredictionInputError):
        service.predict_processing_time([])

    missing_key = dict(valid)
    missing_key.pop("setup_time")
    with pytest.raises(PredictionInputError):
        service.predict_processing_time(missing_key)

    nan_val = dict(valid)
    nan_val["setup_time"] = float("nan")
    with pytest.raises(PredictionInputError):
        service.predict_cost(nan_val)

    bad_type = dict(valid)
    bad_type["quantity"] = "abc"
    with pytest.raises(PredictionInputError):
        service.predict_energy(bad_type)
