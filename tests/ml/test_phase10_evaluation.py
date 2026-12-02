"""Tests for Phase 10 regression/classification evaluators, baselines, CV, residuals, & error analysis."""

import math
from pathlib import Path

import pytest

from src.ml.config.ml_config import MLConfig
from src.ml.evaluation.baseline_models import (
    DomainProcessGroupBaseline,
    MajorityClassBaseline,
    MeanRegressorBaseline,
    MedianRegressorBaseline,
)
from src.ml.evaluation.classification_evaluator import evaluate_classification
from src.ml.evaluation.cross_validation import make_scenario_group_folds, run_scenario_group_cv
from src.ml.evaluation.error_analysis import analyze_errors_by_category
from src.ml.evaluation.overfitting_analysis import (
    analyze_classification_generalization,
    analyze_regression_generalization,
)
from src.ml.evaluation.regression_evaluator import evaluate_regression
from src.ml.evaluation.residual_analysis import analyze_regression_residuals
from src.ml.models.processing_time_model import build_processing_time_models
from src.ml.preprocessing.data_loader import load_enriched_observations, split_by_scenario


def test_regression_evaluator_exact_metrics_and_mape_guards() -> None:
    y_true = [10.0, 20.0, 30.0]
    y_pred = [12.0, 18.0, 33.0]
    res = evaluate_regression(y_true, y_pred, near_zero_threshold=1.0)
    assert res["mae"] == round((2 + 2 + 3) / 3, 4)
    assert res["rmse"] == round(math.sqrt((4 + 4 + 9) / 3), 4)
    assert res["median_ae"] == 2.0
    assert res["mape_valid"] is True

    # Zero target omits MAPE cleanly
    zero_res = evaluate_regression([0.0, 10.0], [1.0, 11.0])
    assert zero_res["mape_pct"] is None
    assert zero_res["mape_valid"] is False

    # Near-zero target warns
    near_res = evaluate_regression([0.4, 2.0], [0.6, 2.2], near_zero_threshold=1.0)
    assert near_res["mape_valid"] is False


def test_classification_evaluator_computes_roc_and_pr_auc() -> None:
    y_true = [0, 0, 1, 1]
    y_pred = [0, 1, 1, 1]
    y_probs = [0.1, 0.6, 0.8, 0.9]
    res = evaluate_classification(y_true, y_pred, y_probs)
    assert res["confusion_matrix"] == {"tn": 1, "fp": 1, "fn": 0, "tp": 2}
    assert res["precision"] == round(2 / 3, 4)
    assert res["recall"] == 1.0
    assert res["roc_auc"] == 1.0
    assert res["pr_auc"] == 1.0


def test_baselines_fit_on_train_and_predict_valid_outputs() -> None:
    rows = [
        {"process_id": "PRC001", "machine_type": "CNC_MILL"},
        {"process_id": "PRC001", "machine_type": "CNC_MILL"},
        {"process_id": "PRC002", "machine_type": "LATHE"},
    ]
    y_reg = [10.0, 20.0, 60.0]

    mean_b = MeanRegressorBaseline().fit(rows, y_reg)
    assert mean_b.predict([{"process_id": "UNSEEN"}]) == [30.0]

    med_b = MedianRegressorBaseline().fit(rows, y_reg)
    assert med_b.predict([{"process_id": "UNSEEN"}]) == [20.0]

    dom_b = DomainProcessGroupBaseline().fit(rows, y_reg)
    assert dom_b.predict([{"process_id": "PRC001", "machine_type": "CNC_MILL"}]) == [15.0]
    assert dom_b.predict([{"process_id": "PRC999", "machine_type": "OTHER"}]) == [30.0]

    maj_b = MajorityClassBaseline().fit(rows, [0, 0, 1])
    assert maj_b.predict(rows) == [0, 0, 0]


def test_scenario_group_cv_never_touches_test_set_and_isolates_folds() -> None:
    rows = load_enriched_observations()
    train_rows, val_rows, test_rows, _ = split_by_scenario(rows, random_seed=42)
    non_test = train_rows + val_rows
    test_scenarios = {r["scenario_id"] for r in test_rows}

    folds = make_scenario_group_folds(non_test, n_splits=4)
    assert len(folds) == 4
    seen = set()
    for f in folds:
        assert test_scenarios.isdisjoint(set(f))
        assert seen.isdisjoint(set(f))
        seen.update(f)

    cfg = MLConfig(random_seed=42)
    cv_res = run_scenario_group_cv(
        non_test_rows=non_test,
        target_name="processing_time",
        model_factory=lambda: build_processing_time_models(cfg)["linear_regression"],
        task_type="regression",
        n_splits=4,
    )
    assert cv_res["test_set_excluded"] is True
    assert cv_res["n_splits"] == 4
    for fold in cv_res["folds"]:
        assert set(fold["train_scenarios"]).isdisjoint(set(fold["eval_scenarios"]))
        assert test_scenarios.isdisjoint(set(fold["eval_scenarios"]))


def test_residual_overfitting_and_error_analysis_small_sample_guards() -> None:
    eval_rows = [
        {"observation_id": f"OBS{i}", "scenario_id": "SC002", "process_id": "PRC001", "machine_type": "CNC", "operation_complexity": 2, "quantity": 10, "batch_size": 10, "machine_workload": 0.5, "product_complexity": 2, "material_type": "STEEL", "process_category": "M"}
        for i in range(6)
    ]
    eval_rows[0]["machine_type"] = "RARE_MACHINE"
    y_true = [20.0, 22.0, 24.0, 26.0, 28.0, 30.0]
    y_pred = [19.0, 21.0, 24.0, 27.0, 29.0, 32.0]

    res = analyze_regression_residuals(eval_rows, y_true, y_pred, "processing_time")
    assert "residual_mean" in res and "correlations_with_residual" in res
    assert res["group_residual_summary"]["machine_type"]["RARE_MACHINE"]["reliable"] is False
    assert res["group_residual_summary"]["machine_type"]["CNC"]["reliable"] is True

    err = analyze_errors_by_category(eval_rows, y_true, y_pred, "regression", min_reliable_n=5)
    assert err["machine_type"]["RARE_MACHINE"]["reliable"] is False
    assert err["machine_type"]["CNC"]["reliable"] is True

    gen = analyze_regression_generalization(
        {
            "train": {"mae": 2.0, "rmse": 3.0, "r2": 0.96},
            "validation": {"mae": 5.5, "rmse": 7.0, "r2": 0.80},
            "test": {"mae": 4.2, "rmse": 5.5, "r2": 0.89},
        },
        {"mae": {"mean": 4.5, "std": 0.8}, "r2": {"mean": 0.85, "std": 0.14}},
    )
    assert gen["status"] in {"moderate_overfitting_variance", "mild_validation_gap_stable_test", "well_generalized"}

    clf_gen = analyze_classification_generalization(
        {
            "train": {"accuracy": 0.99, "precision": 0.9, "recall": 1.0, "f1_score": 0.95, "roc_auc": 1.0, "support_positive": 3},
            "validation": {"accuracy": 1.0, "precision": 0.0, "recall": 0.0, "f1_score": 0.0, "roc_auc": None, "support_positive": 0},
            "test": {"accuracy": 0.9, "precision": 0.0, "recall": 0.0, "f1_score": 0.0, "roc_auc": 0.39, "pr_auc": 0.1, "support_positive": 3},
        },
        {"roc_auc": {"mean": 0.4, "std": 0.1}, "f1_score": {"mean": 0.0, "std": 0.0}},
    )
    assert clf_gen["status"] == "severe_minority_overfitting"
