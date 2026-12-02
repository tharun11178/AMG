"""Leakage-guarded decision-time feature and target extractor."""

from typing import Any, Dict, List, Sequence, Tuple

from src.ml.config.ml_config import (
    ALL_DECISION_TIME_FEATURES,
    CATEGORICAL_FEATURES,
    FORBIDDEN_IDENTIFIER_COLUMNS,
    FORBIDDEN_TARGET_COLUMNS,
    NUMERIC_FEATURES,
    TARGET_DEFINITIONS,
)


class DataLeakageError(ValueError):
    """Raised when forbidden identifier or post-execution target columns appear in input features."""


def validate_no_data_leakage(feature_names: Sequence[str], target_name: str) -> None:
    """Strictly verify that no identifier or post-execution target appears in feature_names."""
    forbidden = set(FORBIDDEN_IDENTIFIER_COLUMNS) | set(FORBIDDEN_TARGET_COLUMNS) | {target_name}
    leaked = sorted(set(feature_names) & forbidden)
    if leaked:
        raise DataLeakageError(
            f"Data leakage detected for target '{target_name}': forbidden columns in features: {leaked}"
        )


def select_features_and_target(
    rows: List[Dict[str, Any]],
    target_name: str,
    numeric_features: Sequence[str] = NUMERIC_FEATURES,
    categorical_features: Sequence[str] = CATEGORICAL_FEATURES,
) -> Tuple[List[Dict[str, Any]], List[float | int], List[str]]:
    """Extract decision-time feature dicts X and target vector y with strict leakage checks."""
    if target_name not in TARGET_DEFINITIONS:
        raise ValueError(f"Unsupported target: {target_name!r}")

    selected_cols = list(numeric_features) + list(categorical_features)
    validate_no_data_leakage(selected_cols, target_name)

    x_rows: List[Dict[str, Any]] = []
    y_vals: List[float | int] = []
    is_clf = TARGET_DEFINITIONS[target_name]["task_type"] == "classification"

    for idx, row in enumerate(rows):
        if target_name not in row or row[target_name] is None:
            raise ValueError(f"Row {idx} is missing target value '{target_name}'.")
        x_rows.append({col: row.get(col) for col in selected_cols})
        y_vals.append(int(row[target_name]) if is_clf else float(row[target_name]))

    return x_rows, y_vals, selected_cols


def get_feature_metadata() -> Dict[str, str]:
    """Return documentation-aligned descriptions of all approved decision-time features."""
    return {col: ("numeric" if col in NUMERIC_FEATURES else "categorical") for col in ALL_DECISION_TIME_FEATURES}
