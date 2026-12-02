"""Feature importance analysis (tree impurity & permutation importance) with causality caveats."""

import copy
import random
from typing import Any, Dict, List, Sequence

from src.ml.evaluation.classification_metrics import compute_classification_metrics
from src.ml.evaluation.regression_metrics import compute_regression_metrics
from src.ml.preprocessing.preprocessing_pipeline import PreprocessingPipeline


def _map_transformed_to_original_feature(transformed_name: str) -> str:
    """Map one-hot encoded column 'process_id=PRC001' back to 'process_id'."""
    if "=" in transformed_name:
        return transformed_name.split("=", 1)[0]
    return transformed_name


def extract_model_native_importance(
    model: object,
    preprocessor: PreprocessingPipeline,
    original_features: Sequence[str],
) -> Dict[str, Any]:
    """Extract aggregated Random Forest impurity importance or linear coefficient magnitudes."""
    transformed_names = preprocessor.get_transformed_feature_names()

    if hasattr(model, "feature_importances_"):
        raw_imp: List[float] = list(getattr(model, "feature_importances_"))
        agg: Dict[str, float] = {f: 0.0 for f in original_features}
        for t_name, imp in zip(transformed_names, raw_imp):
            orig = _map_transformed_to_original_feature(t_name)
            if orig in agg:
                agg[orig] += float(imp)
        ranked = sorted(
            [{"feature": k, "importance": round(v, 5)} for k, v in agg.items()],
            key=lambda x: -x["importance"],
        )
        return {
            "method": "tree_impurity_importance",
            "available": True,
            "ranked_features": ranked,
            "note": "Aggregated normalized Gini/MSE impurity reduction. Does NOT imply causal effect.",
        }

    if hasattr(model, "weights"):
        weights: List[float] = list(getattr(model, "weights"))
        agg_abs: Dict[str, float] = {f: 0.0 for f in original_features}
        for t_name, w in zip(transformed_names, weights):
            orig = _map_transformed_to_original_feature(t_name)
            if orig in agg_abs:
                agg_abs[orig] = max(agg_abs[orig], abs(float(w)))
        total = sum(agg_abs.values()) or 1.0
        ranked = sorted(
            [{"feature": k, "importance": round(v / total, 5)} for k, v in agg_abs.items()],
            key=lambda x: -x["importance"],
        )
        return {
            "method": "normalized_abs_coefficient_magnitude",
            "available": True,
            "ranked_features": ranked,
            "note": "Normalized absolute weight magnitude on standardized inputs; sensitive to collinearity and does NOT establish causality.",
        }

    return {
        "method": "none",
        "available": False,
        "ranked_features": [],
        "note": "Model does not expose native feature importance.",
    }


def compute_permutation_importance(
    model: object,
    preprocessor: PreprocessingPipeline,
    eval_rows: List[Dict[str, Any]],
    y_eval: Sequence[float | int],
    feature_names: Sequence[str],
    task_type: str,
    random_seed: int = 42,
    n_repeats: int = 5,
) -> Dict[str, Any]:
    """Measure metric degradation when shuffling each decision-time feature on eval_rows."""
    if len(eval_rows) < 2:
        return {"method": "permutation_importance", "available": False, "ranked_features": [], "note": "Too few eval rows."}

    x_base = preprocessor.transform(eval_rows)
    if task_type == "regression":
        base_score = compute_regression_metrics(y_eval, model.predict(x_base))["mae"]  # type: ignore[arg-type,attr-defined]
        metric_name = "mae_increase"
    else:
        base_score = compute_classification_metrics(y_eval, model.predict(x_base))["f1_score"]  # type: ignore[arg-type,attr-defined]
        metric_name = "f1_drop"

    rng = random.Random(random_seed)
    results: List[Dict[str, Any]] = []
    for col in feature_names:
        deltas: List[float] = []
        col_vals = [r[col] for r in eval_rows]
        for _ in range(n_repeats):
            shuffled_vals = list(col_vals)
            rng.shuffle(shuffled_vals)
            perm_rows = copy.deepcopy(eval_rows)
            for idx, val in enumerate(shuffled_vals):
                perm_rows[idx][col] = val
            x_perm = preprocessor.transform(perm_rows)
            if task_type == "regression":
                perm_mae = compute_regression_metrics(y_eval, model.predict(x_perm))["mae"]  # type: ignore[arg-type,attr-defined]
                deltas.append(perm_mae - base_score)
            else:
                perm_f1 = compute_classification_metrics(y_eval, model.predict(x_perm))["f1_score"]  # type: ignore[arg-type,attr-defined]
                deltas.append(base_score - perm_f1)
        mean_delta = sum(deltas) / len(deltas)
        results.append({"feature": col, "importance": round(mean_delta, 5)})

    results.sort(key=lambda x: -x["importance"])
    return {
        "method": "permutation_importance",
        "metric": metric_name,
        "available": True,
        "ranked_features": results,
        "note": "Measures predictive reliance on held-out rows; correlated features can split importance, and importance does NOT imply causality.",
    }
