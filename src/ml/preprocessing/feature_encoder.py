"""Pure-Python numeric imputer/scaler and categorical one-hot encoder fitted on train only."""

import math
import statistics
from typing import Any, Dict, List, Sequence


class NumericTransformer:
    """Median imputer + standard scaler fitted strictly on training observations."""

    def __init__(self, feature_names: Sequence[str]) -> None:
        self.feature_names = list(feature_names)
        self.medians: Dict[str, float] = {}
        self.means: Dict[str, float] = {}
        self.stds: Dict[str, float] = {}
        self.is_fitted = False

    def fit(self, rows: List[Dict[str, Any]]) -> "NumericTransformer":
        for col in self.feature_names:
            vals = [float(r[col]) for r in rows if r.get(col) is not None and not _is_nan(r[col])]
            med = float(statistics.median(vals)) if vals else 0.0
            self.medians[col] = med
            imputed = [float(r[col]) if (r.get(col) is not None and not _is_nan(r[col])) else med for r in rows]
            mean_v = float(statistics.mean(imputed)) if imputed else 0.0
            std_v = float(statistics.pstdev(imputed)) if len(imputed) >= 2 else 1.0
            self.means[col] = mean_v
            self.stds[col] = std_v if std_v > 1e-12 else 1.0
        self.is_fitted = True
        return self

    def transform(self, rows: List[Dict[str, Any]]) -> List[List[float]]:
        if not self.is_fitted:
            raise RuntimeError("NumericTransformer must be fitted before transform().")
        matrix: List[List[float]] = []
        for row in rows:
            vec: List[float] = []
            for col in self.feature_names:
                raw = row.get(col)
                val = self.medians[col] if (raw is None or _is_nan(raw)) else float(raw)
                vec.append((val - self.means[col]) / self.stds[col])
            matrix.append(vec)
        return matrix


class CategoricalOneHotEncoder:
    """Most-frequent imputer + one-hot encoder handling unseen categories safely."""

    def __init__(self, feature_names: Sequence[str]) -> None:
        self.feature_names = list(feature_names)
        self.modes: Dict[str, str] = {}
        self.categories: Dict[str, List[str]] = {}
        self.output_names: List[str] = []
        self.is_fitted = False

    def fit(self, rows: List[Dict[str, Any]]) -> "CategoricalOneHotEncoder":
        self.output_names = []
        for col in self.feature_names:
            vals = [str(r[col]).strip() for r in rows if r.get(col) is not None and str(r[col]).strip() != ""]
            if vals:
                mode_val = max(set(vals), key=vals.count)
                cats = sorted(set(vals))
            else:
                mode_val = "__MISSING__"
                cats = [mode_val]
            self.modes[col] = mode_val
            self.categories[col] = cats
            for cat in cats:
                self.output_names.append(f"{col}={cat}")
        self.is_fitted = True
        return self

    def transform(self, rows: List[Dict[str, Any]]) -> List[List[float]]:
        if not self.is_fitted:
            raise RuntimeError("CategoricalOneHotEncoder must be fitted before transform().")
        matrix: List[List[float]] = []
        for row in rows:
            vec: List[float] = []
            for col in self.feature_names:
                raw = row.get(col)
                val = self.modes[col] if (raw is None or str(raw).strip() == "") else str(raw).strip()
                cats = self.categories[col]
                # Unseen categories safely produce all-zeros vector for that feature
                for cat in cats:
                    vec.append(1.0 if val == cat else 0.0)
            matrix.append(vec)
        return matrix


def _is_nan(val: Any) -> bool:
    return isinstance(val, float) and math.isnan(val)
