"""Unified reusable PredictionService loading saved Phase 9 ML artifacts."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from src.ml.prediction.cost_predictor import CostPredictor
from src.ml.prediction.energy_predictor import EnergyPredictor
from src.ml.prediction.processing_time_predictor import ProcessingTimePredictor
from src.ml.prediction.quality_predictor import QualityPredictor


class PredictionService:
    """Reusable inference facade for Processing Time, Cost, Energy, and Quality Risk."""

    def __init__(
        self,
        artifacts_dir: Path = Path("artifacts/ml_models"),
        regression_model_name: str = "random_forest",
        classification_model_name: str = "random_forest",
        use_selected: bool = False,
    ) -> None:
        self.artifacts_dir = artifacts_dir
        self.use_selected = use_selected
        self.time_predictor = self._init_predictor("processing_time", ProcessingTimePredictor, regression_model_name, artifacts_dir, use_selected)
        self.cost_predictor = self._init_predictor("cost", CostPredictor, regression_model_name, artifacts_dir, use_selected)
        self.energy_predictor = self._init_predictor("energy", EnergyPredictor, regression_model_name, artifacts_dir, use_selected)
        self.quality_predictor: Optional[QualityPredictor]
        self.quality_unavailable_reason: Optional[str] = None
        if use_selected:
            try:
                self.quality_predictor = self._init_predictor("quality", QualityPredictor, classification_model_name, artifacts_dir, True)
            except (FileNotFoundError, RuntimeError) as exc:
                self.quality_predictor = None
                self.quality_unavailable_reason = str(exc)
        else:
            self.quality_predictor = QualityPredictor(classification_model_name, artifacts_dir)

    @staticmethod
    def _init_predictor(
        target_folder: str,
        cls: type,
        model_name: str,
        artifacts_dir: Path,
        use_selected: bool,
    ) -> Any:
        inst = object.__new__(cls)
        super(cls, inst).__init__(
            target_folder=target_folder,
            model_name=None if use_selected else model_name,
            artifacts_dir=artifacts_dir,
            use_selected=use_selected,
        )
        return inst

    @classmethod
    def from_selected(cls, selected_dir: Path = Path("artifacts/ml_models/selected")) -> "PredictionService":
        """Load Phase 10 approved selected models from artifacts/ml_models/selected/."""
        return cls(artifacts_dir=selected_dir, use_selected=True)

    @staticmethod
    def _as_batch(features: Union[Dict[str, Any], List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        return [features] if isinstance(features, dict) else list(features)

    def predict_processing_time(
        self, features: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        return self.time_predictor.predict(self._as_batch(features))

    def predict_cost(
        self, features: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        return self.cost_predictor.predict(self._as_batch(features))

    def predict_energy(
        self, features: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        return self.energy_predictor.predict(self._as_batch(features))

    def predict_quality(
        self, features: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        if self.quality_predictor is None:
            raise RuntimeError(self.quality_unavailable_reason or "No reliable quality model selected.")
        return self.quality_predictor.predict(self._as_batch(features))

    def predict_all(
        self, features: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """Predict all available manufacturing outcomes for one or more candidate operations."""
        batch = self._as_batch(features)
        times = self.time_predictor.predict(batch)
        costs = self.cost_predictor.predict(batch)
        energies = self.energy_predictor.predict(batch)
        if self.quality_predictor is not None:
            qualities = self.quality_predictor.predict(batch)
        else:
            qualities = [
                {
                    "predicted_quality_label": None,
                    "quality_risk_probability": None,
                    "quality_status": self.quality_unavailable_reason or "No reliable model selected for this prediction task.",
                }
                for _ in batch
            ]

        combined: List[Dict[str, Any]] = []
        for t, c, e, q in zip(times, costs, energies, qualities):
            merged = {
                **t,
                **c,
                **e,
                **q,
                "models": {
                    "processing_time": t["model_name"],
                    "cost": c["model_name"],
                    "energy_kwh": e["model_name"],
                    "quality_label": q.get("model_name"),
                },
            }
            combined.append(merged)
        return combined
