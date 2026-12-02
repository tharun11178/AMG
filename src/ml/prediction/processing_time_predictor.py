"""Processing time predictor wrapper."""

from pathlib import Path
from typing import Any, Dict, List

from src.ml.prediction.base_predictor import BaseTargetPredictor


class ProcessingTimePredictor(BaseTargetPredictor):
    """Predicts operation processing duration in minutes using saved artifacts."""

    def __init__(
        self,
        model_name: str = "random_forest",
        artifacts_dir: Path = Path("artifacts/ml_models"),
    ) -> None:
        super().__init__(target_folder="processing_time", model_name=model_name, artifacts_dir=artifacts_dir)

    def predict(self, inputs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        prepared = self.validate_and_prepare_inputs(inputs)
        x_mat = self.preprocessor.transform(prepared)
        raw_preds = self.model.predict(x_mat)
        return [
            {
                "predicted_processing_time_min": round(max(0.1, float(pred)), 3),
                "unit": "minutes",
                "model_name": self.model_name,
            }
            for pred in raw_preds
        ]
