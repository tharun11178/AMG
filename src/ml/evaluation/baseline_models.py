"""Simple non-ML reference baselines for regression and classification comparison."""

from collections import defaultdict
from statistics import median
from typing import Any, Dict, List, Sequence, Tuple


class MeanRegressorBaseline:
    """Predicts the training-set arithmetic mean for every unseen row."""

    def __init__(self) -> None:
        self.mean_value: float = 0.0
        self.is_fitted = False

    def fit(self, rows: List[Dict[str, Any]], y: Sequence[float]) -> "MeanRegressorBaseline":
        if not y:
            raise ValueError("Cannot fit MeanRegressorBaseline on empty targets.")
        self.mean_value = sum(float(v) for v in y) / len(y)
        self.is_fitted = True
        return self

    def predict(self, rows: List[Dict[str, Any]]) -> List[float]:
        if not self.is_fitted:
            raise RuntimeError("MeanRegressorBaseline must be fitted first.")
        return [self.mean_value for _ in rows]


class MedianRegressorBaseline:
    """Predicts the training-set median for every unseen row."""

    def __init__(self) -> None:
        self.median_value: float = 0.0
        self.is_fitted = False

    def fit(self, rows: List[Dict[str, Any]], y: Sequence[float]) -> "MedianRegressorBaseline":
        if not y:
            raise ValueError("Cannot fit MedianRegressorBaseline on empty targets.")
        self.median_value = float(median(float(v) for v in y))
        self.is_fitted = True
        return self

    def predict(self, rows: List[Dict[str, Any]]) -> List[float]:
        if not self.is_fitted:
            raise RuntimeError("MedianRegressorBaseline must be fitted first.")
        return [self.median_value for _ in rows]


class DomainProcessGroupBaseline:
    """Simple domain heuristic: training-set mean target per (process_id, machine_type) fallback to process_id/global."""

    def __init__(self) -> None:
        self.pair_means: Dict[Tuple[str, str], float] = {}
        self.process_means: Dict[str, float] = {}
        self.global_mean: float = 0.0
        self.is_fitted = False

    def fit(self, rows: List[Dict[str, Any]], y: Sequence[float]) -> "DomainProcessGroupBaseline":
        if not rows or len(rows) != len(y):
            raise ValueError("Rows and targets must be non-empty and aligned.")
        pair_buckets: Dict[Tuple[str, str], List[float]] = defaultdict(list)
        proc_buckets: Dict[str, List[float]] = defaultdict(list)

        for r, val in zip(rows, y):
            p = str(r.get("process_id", "UNKNOWN"))
            m = str(r.get("machine_type", "UNKNOWN"))
            pair_buckets[(p, m)].append(float(val))
            proc_buckets[p].append(float(val))

        self.pair_means = {k: sum(v) / len(v) for k, v in pair_buckets.items()}
        self.process_means = {k: sum(v) / len(v) for k, v in proc_buckets.items()}
        self.global_mean = sum(float(v) for v in y) / len(y)
        self.is_fitted = True
        return self

    def predict(self, rows: List[Dict[str, Any]]) -> List[float]:
        if not self.is_fitted:
            raise RuntimeError("DomainProcessGroupBaseline must be fitted first.")
        preds: List[float] = []
        for r in rows:
            p = str(r.get("process_id", "UNKNOWN"))
            m = str(r.get("machine_type", "UNKNOWN"))
            if (p, m) in self.pair_means:
                preds.append(self.pair_means[(p, m)])
            elif p in self.process_means:
                preds.append(self.process_means[p])
            else:
                preds.append(self.global_mean)
        return preds


class MajorityClassBaseline:
    """Always predicts the most frequent class observed in training data."""

    def __init__(self) -> None:
        self.majority_class: int = 0
        self.pos_rate: float = 0.0
        self.is_fitted = False

    def fit(self, rows: List[Dict[str, Any]], y: Sequence[int]) -> "MajorityClassBaseline":
        if not y:
            raise ValueError("Cannot fit MajorityClassBaseline on empty targets.")
        n_pos = sum(1 for v in y if int(v) == 1)
        n_neg = len(y) - n_pos
        self.majority_class = 1 if n_pos > n_neg else 0
        self.pos_rate = n_pos / len(y)
        self.is_fitted = True
        return self

    def predict(self, rows: List[Dict[str, Any]]) -> List[int]:
        if not self.is_fitted:
            raise RuntimeError("MajorityClassBaseline must be fitted first.")
        return [self.majority_class for _ in rows]

    def predict_proba(self, rows: List[Dict[str, Any]]) -> List[Tuple[float, float]]:
        if not self.is_fitted:
            raise RuntimeError("MajorityClassBaseline must be fitted first.")
        return [(1.0 - self.pos_rate, self.pos_rate) for _ in rows]
