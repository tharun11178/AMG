"""Scenario-grouped K-Fold Cross-Validation strictly excluding held-out Test scenarios."""

from collections import defaultdict
import math
from typing import Any, Callable, Dict, List, Optional, Sequence

from src.ml.evaluation.classification_evaluator import evaluate_classification
from src.ml.evaluation.regression_evaluator import evaluate_regression
from src.ml.preprocessing.feature_selector import select_features_and_target
from src.ml.preprocessing.preprocessing_pipeline import PreprocessingPipeline


def _mean_and_std(values: Sequence[Optional[float]]) -> Dict[str, Optional[float]]:
    valid = [float(v) for v in values if v is not None]
    if not valid:
        return {"mean": None, "std": None, "min": None, "max": None, "n_valid_folds": 0}
    mean_v = sum(valid) / len(valid)
    if len(valid) >= 2:
        var = sum((x - mean_v) ** 2 for x in valid) / (len(valid) - 1)
        std_v = math.sqrt(var)
    else:
        std_v = 0.0
    return {
        "mean": round(mean_v, 4),
        "std": round(std_v, 4),
        "min": round(min(valid), 4),
        "max": round(max(valid), 4),
        "n_valid_folds": len(valid),
    }


def make_scenario_group_folds(
    non_test_rows: List[Dict[str, Any]],
    n_splits: int = 4,
) -> List[List[str]]:
    """Partition non-test scenario_ids into balanced folds with zero overlap."""
    by_sc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in non_test_rows:
        by_sc[str(r["scenario_id"])].append(r)

    scenarios = sorted(by_sc.keys())
    if len(scenarios) < n_splits:
        raise ValueError(f"Need at least {n_splits} non-test scenarios for {n_splits}-fold CV, got {len(scenarios)}.")

    # Sort defect-bearing scenarios first so defects spread across distinct folds when possible
    ordered = sorted(
        scenarios,
        key=lambda sc: (-sum(int(r.get("quality_label", 0)) for r in by_sc[sc]), sc),
    )

    folds: List[List[str]] = [[] for _ in range(n_splits)]
    for idx, sc in enumerate(ordered):
        folds[idx % n_splits].append(sc)
    return [sorted(f) for f in folds]


def run_scenario_group_cv(
    non_test_rows: List[Dict[str, Any]],
    target_name: str,
    model_factory: Callable[[], Any],
    task_type: str,
    n_splits: int = 4,
    baseline_factory: Optional[Callable[[], Any]] = None,
) -> Dict[str, Any]:
    """Run leak-free Scenario-Grouped K-Fold CV strictly on non-test rows (Train + Val)."""
    folds = make_scenario_group_folds(non_test_rows, n_splits=n_splits)
    non_test_scenarios = sorted({str(r["scenario_id"]) for r in non_test_rows})

    fold_results: List[Dict[str, Any]] = []
    oof_rows: List[Dict[str, Any]] = []
    oof_actuals: List[float | int] = []
    oof_preds: List[float | int] = []
    oof_probs: List[float] = []

    for fold_idx, val_scenarios in enumerate(folds):
        val_set = set(val_scenarios)
        fold_train = [r for r in non_test_rows if str(r["scenario_id"]) not in val_set]
        fold_val = [r for r in non_test_rows if str(r["scenario_id"]) in val_set]

        fold_train_scs = {str(r["scenario_id"]) for r in fold_train}
        assert fold_train_scs.isdisjoint(val_set), "Scenario leakage across CV fold!"

        x_tr_raw, y_tr, _ = select_features_and_target(fold_train, target_name)
        x_va_raw, y_va, _ = select_features_and_target(fold_val, target_name)

        if baseline_factory is not None:
            model = baseline_factory()
            model.fit(x_tr_raw, y_tr)
            preds = model.predict(x_va_raw)
            probs = [p[1] for p in model.predict_proba(x_va_raw)] if hasattr(model, "predict_proba") else None
        else:
            preprocessor = PreprocessingPipeline()
            x_tr = preprocessor.fit_transform(x_tr_raw)
            x_va = preprocessor.transform(x_va_raw)
            model = model_factory()
            model.fit(x_tr, y_tr)
            preds = model.predict(x_va)
            probs = [p[1] for p in model.predict_proba(x_va)] if task_type == "classification" else None

        if task_type == "regression":
            metrics = evaluate_regression(y_va, preds)
        else:
            metrics = evaluate_classification(y_va, preds, probs)
            oof_probs.extend(probs or [])

        oof_rows.extend(fold_val)
        oof_actuals.extend(y_va)
        oof_preds.extend(preds)

        fold_results.append(
            {
                "fold": fold_idx + 1,
                "train_scenarios": sorted(fold_train_scs),
                "eval_scenarios": sorted(val_set),
                "n_train": len(fold_train),
                "n_eval": len(fold_val),
                "metrics": metrics,
            }
        )

    if task_type == "regression":
        summary = {
            "mae": _mean_and_std([f["metrics"]["mae"] for f in fold_results]),
            "rmse": _mean_and_std([f["metrics"]["rmse"] for f in fold_results]),
            "r2": _mean_and_std([f["metrics"]["r2"] for f in fold_results]),
            "median_ae": _mean_and_std([f["metrics"]["median_ae"] for f in fold_results]),
        }
    else:
        summary = {
            "accuracy": _mean_and_std([f["metrics"]["accuracy"] for f in fold_results]),
            "precision": _mean_and_std([f["metrics"]["precision"] for f in fold_results]),
            "recall": _mean_and_std([f["metrics"]["recall"] for f in fold_results]),
            "f1_score": _mean_and_std([f["metrics"]["f1_score"] for f in fold_results]),
            "roc_auc": _mean_and_std([f["metrics"]["roc_auc"] for f in fold_results]),
            "pr_auc": _mean_and_std([f["metrics"]["pr_auc"] for f in fold_results]),
        }

    return {
        "split_method": "StratifiedScenarioGroupKFold (non-test scenarios only)",
        "n_splits": n_splits,
        "non_test_scenarios": non_test_scenarios,
        "non_test_rows": len(non_test_rows),
        "test_set_excluded": True,
        "folds": fold_results,
        "summary": summary,
        "oof": {
            "rows": oof_rows,
            "actuals": oof_actuals,
            "preds": oof_preds,
            "probs": oof_probs,
        },
    }
