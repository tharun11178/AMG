"""Reusable base predictor helper with schema validation and NaN/type safeguards."""

import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.ml.config.ml_config import CATEGORICAL_FEATURES, FORBIDDEN_TARGET_COLUMNS, NUMERIC_FEATURES
from src.ml.training.model_registry import load_model_artifacts, load_selected_model_bundle


class PredictionInputError(ValueError):
    """Raised when prediction inputs fail schema, type, or finite-value validation."""


class BaseTargetPredictor:
    """Loads saved model + preprocessing pipeline once and serves validated predictions."""

    def __init__(
        self,
        target_folder: str,
        model_name: Optional[str],
        artifacts_dir: Path = Path("artifacts/ml_models"),
        use_selected: bool = False,
    ) -> None:
        self.target_folder = target_folder
        if use_selected:
            bundle = load_selected_model_bundle(artifacts_dir, target_folder)
            self.model_name = str(bundle["metadata"]["model_name"])
        else:
            if not model_name:
                raise ValueError("model_name is required when use_selected=False.")
            self.model_name = model_name
            bundle = load_model_artifacts(artifacts_dir, target_folder, model_name)
        self.model = bundle["model"]
        self.preprocessor = bundle["preprocessor"]
        self.metadata = bundle["metadata"]
        self.expected_features: List[str] = list(self.metadata["feature_list"])

    def validate_and_prepare_inputs(self, raw_inputs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not raw_inputs:
            raise PredictionInputError("Input batch cannot be empty.")

        prepared: List[Dict[str, Any]] = []
        numeric_set = set(NUMERIC_FEATURES)
        cat_set = set(CATEGORICAL_FEATURES)

        for idx, row in enumerate(raw_inputs):
            if not isinstance(row, dict):
                raise PredictionInputError(f"Row {idx} must be a dict, got {type(row).__name__}.")

            missing_required = [f for f in self.expected_features if f not in row]
            if missing_required:
                raise PredictionInputError(
                    f"Row {idx} missing expected feature keys: {missing_required[:10]}"
                )

            cleaned_row: Dict[str, Any] = {}
            for feat in self.expected_features:
                val = row.get(feat)
                if feat in numeric_set:
                    if val is not None:
                        if isinstance(val, bool) or not isinstance(val, (int, float)):
                            try:
                                val = float(val)
                            except (TypeError, ValueError) as exc:
                                raise PredictionInputError(
                                    f"Row {idx} numeric feature '{feat}' has invalid value {val!r}."
                                ) from exc
                        if math.isnan(float(val)) or math.isinf(float(val)):
                            raise PredictionInputError(f"Row {idx} numeric feature '{feat}' is NaN/Inf.")
                elif feat in cat_set:
                    if val is not None and not isinstance(val, str):
                        val = str(val)
                cleaned_row[feat] = val

            # Warn/strip any accidentally passed target columns cleanly (never passed to model)
            for forbidden in FORBIDDEN_TARGET_COLUMNS:
                cleaned_row.pop(forbidden, None)

            prepared.append(cleaned_row)

        return prepared
