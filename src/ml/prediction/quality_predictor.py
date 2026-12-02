"""Quality risk binary classification predictor wrapper."""

from pathlib import Path
from typing import Any, Dict, List

from src.ml.prediction.base_predictor import BaseTargetPredictor


class QualityPredictor(BaseTargetPredictor):
    """Predicts quality issue class (0/1) and estimated defect probability."""

    def __init__(
        self,
        model_name: str = "random_forest",
        artifacts_dir: Path = Path("artifacts/ml_models"),
    ) -> None:
        super().__init__(target_folder="quality", model_name=model_name, artifacts_dir=artifacts_dir)

    def predict(self, inputs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        prepared = self.validate_and_prepare_inputs(inputs)
        x_mat = self.preprocessor.transform(prepared)
        probs = self.model.predict_proba(x_mat)
        preds = self.model.predict(x_mat)
        return [
            {
                "predicted_quality_label": int(cls_pred),
                "quality_risk_probability": round(float(p_pair[1]), 4),
                "model_name": self.model_name,
            }
            for cls_pred, p_pair in zip(preds, probs)
        ]
