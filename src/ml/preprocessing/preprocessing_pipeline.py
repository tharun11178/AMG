"""Reusable preprocessing pipeline combining numeric and categorical transformers."""

from typing import Any, Dict, List, Sequence

from src.ml.config.ml_config import CATEGORICAL_FEATURES, NUMERIC_FEATURES
from src.ml.preprocessing.feature_encoder import CategoricalOneHotEncoder, NumericTransformer


class PreprocessingPipeline:
    """Fits on training data only and transforms train/val/test/inference rows identically."""

    def __init__(
        self,
        numeric_features: Sequence[str] = NUMERIC_FEATURES,
        categorical_features: Sequence[str] = CATEGORICAL_FEATURES,
    ) -> None:
        self.numeric_features = list(numeric_features)
        self.categorical_features = list(categorical_features)
        self.numeric_transformer = NumericTransformer(self.numeric_features)
        self.categorical_encoder = CategoricalOneHotEncoder(self.categorical_features)
        self.is_fitted = False

    def fit(self, train_rows: List[Dict[str, Any]]) -> "PreprocessingPipeline":
        if not train_rows:
            raise ValueError("Cannot fit PreprocessingPipeline on empty training data.")
        self.numeric_transformer.fit(train_rows)
        self.categorical_encoder.fit(train_rows)
        self.is_fitted = True
        return self

    def transform(self, rows: List[Dict[str, Any]]) -> List[List[float]]:
        if not self.is_fitted:
            raise RuntimeError("PreprocessingPipeline must be fitted before transform().")
        num_mat = self.numeric_transformer.transform(rows)
        cat_mat = self.categorical_encoder.transform(rows)
        return [n_vec + c_vec for n_vec, c_vec in zip(num_mat, cat_mat)]

    def fit_transform(self, train_rows: List[Dict[str, Any]]) -> List[List[float]]:
        self.fit(train_rows)
        return self.transform(train_rows)

    def get_transformed_feature_names(self) -> List[str]:
        return list(self.numeric_features) + list(self.categorical_encoder.output_names)
