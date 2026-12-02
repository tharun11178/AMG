"""Reusable binary classification training helper for quality_label."""

from typing import Any, Dict, List

from src.ml.evaluation.classification_metrics import compute_classification_metrics
from src.ml.preprocessing.feature_selector import select_features_and_target
from src.ml.preprocessing.preprocessing_pipeline import PreprocessingPipeline


def train_and_evaluate_classifier(
    model_name: str,
    model: object,
    target_name: str,
    train_rows: List[Dict[str, Any]],
    val_rows: List[Dict[str, Any]],
    test_rows: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Fit preprocessing on train only, train classifier, and compute train/val/test metrics."""
    x_train_raw, y_train, feature_list = select_features_and_target(train_rows, target_name)
    x_val_raw, y_val, _ = select_features_and_target(val_rows, target_name)
    x_test_raw, y_test, _ = select_features_and_target(test_rows, target_name)

    preprocessor = PreprocessingPipeline()
    x_train = preprocessor.fit_transform(x_train_raw)
    x_val = preprocessor.transform(x_val_raw)
    x_test = preprocessor.transform(x_test_raw)

    model.fit(x_train, y_train)  # type: ignore[attr-defined]

    prob_train = [p[1] for p in model.predict_proba(x_train)]  # type: ignore[attr-defined]
    prob_val = [p[1] for p in model.predict_proba(x_val)]  # type: ignore[attr-defined]
    prob_test = [p[1] for p in model.predict_proba(x_test)]  # type: ignore[attr-defined]

    pred_train = model.predict(x_train)  # type: ignore[attr-defined]
    pred_val = model.predict(x_val)  # type: ignore[attr-defined]
    pred_test = model.predict(x_test)  # type: ignore[attr-defined]

    return {
        "model_name": model_name,
        "model": model,
        "preprocessor": preprocessor,
        "feature_list": feature_list,
        "x_test_raw": x_test_raw,
        "y_test": y_test,
        "metrics": {
            "train": compute_classification_metrics(y_train, pred_train, prob_train),
            "validation": compute_classification_metrics(y_val, pred_val, prob_val),
            "test": compute_classification_metrics(y_test, pred_test, prob_test),
        },
    }
