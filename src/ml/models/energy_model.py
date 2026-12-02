"""Energy consumption regression model factory."""

from typing import Dict

from src.ml.config.ml_config import MLConfig
from src.ml.models.base_models import LinearRegressionModel, RandomForestRegressorModel


def build_energy_models(config: MLConfig) -> Dict[str, object]:
    """Instantiate initial regression models for target 'energy_kwh' (kWh)."""
    return {
        "linear_regression": LinearRegressionModel(alpha=config.ridge_alpha),
        "random_forest": RandomForestRegressorModel(
            n_estimators=config.n_estimators,
            max_depth=config.rf_max_depth,
            min_samples_leaf=config.rf_min_samples_leaf,
            random_seed=config.random_seed + 200,
        ),
    }
