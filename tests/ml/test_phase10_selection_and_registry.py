"""Tests for Phase 10 model selection logic, evaluation pipeline, registry, visualizations, & selected service."""

import json
import math
from pathlib import Path

import pytest

from src.ml.config.ml_config import MLConfig
from src.ml.evaluation.evaluation_pipeline import run_evaluation_pipeline
from src.ml.evaluation.model_selection import select_classification_model
from src.ml.prediction.base_predictor import PredictionInputError
from src.ml.prediction.prediction_service import PredictionService
from src.ml.preprocessing.data_loader import load_enriched_observations
from src.ml.training.model_registry import load_selected_model_bundle


def test_classification_selection_rejects_zero_recall_and_selects_valid_classifier() -> None:
    maj_base = {"majority_baseline": {"splits": {"test": {"f1_score": 0.0}}}}
    weak_evals = {
        "logistic_regression": {
            "splits": {
                "train": {"f1_score": 0.31},
                "test": {"f1_score": 0.0, "recall": 0.0, "precision": 0.0, "roc_auc": 0.75, "support_positive": 3, "confusion_matrix": {"tn": 27, "fp": 0, "fn": 3, "tp": 0}},
            },
            "cv": {"summary": {"f1_score": {"mean": 0.0}}},
            "generalization": {"status": "positive_class_threshold_collapse_under_scarcity"},
        }
    }
    rejected = select_classification_model("quality_label", weak_evals, maj_base)
    assert rejected["status"] == "no_reliable_model_selected"
    assert rejected["decision_message"] == "No reliable model selected for this prediction task."

    strong_evals = {
        "logistic_regression": {
            "splits": {
                "train": {"f1_score": 0.78},
                "test": {"f1_score": 0.75, "recall": 0.80, "precision": 0.71, "roc_auc": 0.88, "pr_auc": 0.82, "support_positive": 10, "confusion_matrix": {"tn": 85, "fp": 3, "fn": 2, "tp": 8}},
            },
            "cv": {"summary": {"f1_score": {"mean": 0.72}}},
            "generalization": {"status": "reasonably_generalized"},
        }
    }
    accepted = select_classification_model("quality_label", strong_evals, maj_base)
    assert accepted["status"] == "selected"
    assert accepted["selected_model"] == "logistic_regression"


def test_phase10_end_to_end_pipeline_artifacts_and_reproducibility(tmp_path: Path) -> None:
    cfg = MLConfig(dataset_version="v1", random_seed=42)
    reports_dir = tmp_path / "phase10_reports"
    selected_root = tmp_path / "selected"
    registry_path = tmp_path / "model_registry.json"

    report = run_evaluation_pipeline(
        config=cfg,
        phase10_reports_dir=reports_dir,
        selected_root=selected_root,
        registry_path=registry_path,
        n_cv_splits=4,
    )

    assert (reports_dir / "evaluation_report.json").exists()
    assert (reports_dir / "evaluation_summary.md").exists()
    assert registry_path.exists()
    assert len(report["visualizations"]) >= 12
    for v_path in report["visualizations"]:
        assert Path(v_path).exists()

    # Check selected bundles for regression targets & honest non-selection for quality
    for folder in ("processing_time", "cost", "energy"):
        bundle = load_selected_model_bundle(selected_root, folder)
        assert bundle["metadata"]["selected_status"] == "selected"
        assert bundle["metadata"]["data_provenance"] == "synthetic"

    q_status = json.loads((selected_root / "quality" / "selection_status.json").read_text(encoding="utf-8"))
    assert q_status["status"] == "no_reliable_model_selected"

    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    assert registry["total_models"] == 8
    assert len([m for m in registry["models"] if m["lifecycle_status"] == "selected"]) == 3
    assert len([m for m in registry["models"] if m["lifecycle_status"] == "rejected"]) == 5


def test_prediction_service_loads_phase10_selected_models_safely() -> None:
    selected_root = Path("artifacts/ml_models/selected")
    service = PredictionService.from_selected(selected_root)

    row = load_enriched_observations()[0]
    features = {k: row[k] for k in service.time_predictor.expected_features}

    preds = service.predict_all(features)[0]
    assert math.isfinite(preds["predicted_processing_time_min"]) and preds["predicted_processing_time_min"] > 0
    assert math.isfinite(preds["predicted_cost_inr"]) and preds["predicted_cost_inr"] >= 0
    assert math.isfinite(preds["predicted_energy_kwh"]) and preds["predicted_energy_kwh"] >= 0
    assert preds["predicted_quality_label"] is None
    assert "No reliable model selected" in preds["quality_status"]

    with pytest.raises(RuntimeError):
        service.predict_quality(features)

    bad = dict(features)
    bad.pop("setup_time")
    with pytest.raises(PredictionInputError):
        service.predict_processing_time(bad)
