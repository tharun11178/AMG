"""Energy consumption predictor wrapper."""

from pathlib import Path
from typing import Any, Dict, List

from src.ml.prediction.base_predictor import BaseTargetPredictor


class EnergyPredictor(BaseTargetPredictor):
    """Predicts operation energy consumption in kWh using saved artifacts."""

    def __init__(
        self,
        model_name: str = "random_forest",
        artifacts_dir: Path = Path("artifacts/ml_models"),
    ) -> None:
        super().__init__(target_folder="energy", model_name=model_name, artifacts_dir=artifacts_dir)

    def predict(self, inputs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        prepared = self.validate_and_prepare_inputs(inputs)
        x_mat = self.preprocessor.transform(prepared)
        raw_preds = self.model.predict(x_mat)
        return [
            {
                "predicted_energy_kwh": round(max(0.0, float(pred)), 4),
                "unit": "kWh",
                "model_name": self.model_name,
            }
            for pred in raw_preds
        ]
