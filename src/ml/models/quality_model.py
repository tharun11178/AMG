"""Quality risk binary classification model factory."""

from typing import Dict

from src.ml.config.ml_config import MLConfig
from src.ml.models.base_models import LogisticRegressionModel, RandomForestClassifierModel


def build_quality_models(config: MLConfig) -> Dict[str, object]:
    """Instantiate initial classification models for target 'quality_label' (0=Acceptable, 1=Defect)."""
    return {
        "logistic_regression": LogisticRegressionModel(
            learning_rate=config.logistic_lr,
            epochs=config.logistic_epochs,
            l2_penalty=config.logistic_l2,
            balanced=True,
        ),
        "random_forest": RandomForestClassifierModel(
            n_estimators=config.n_estimators,
            max_depth=config.rf_max_depth,
            min_samples_leaf=config.rf_min_samples_leaf,
            random_seed=config.random_seed + 300,
            balanced=True,
        ),
    }
