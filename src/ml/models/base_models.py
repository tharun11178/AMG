"""Pure-Python deterministic ML models (Linear, Logistic, CART Decision Trees, Random Forests)."""

from dataclasses import dataclass
import math
import random
from typing import Any, List, Optional, Sequence, Tuple


def _solve_linear_system(a: List[List[float]], b: List[float]) -> List[float]:
    """Solve Ax = b via Gaussian elimination with partial pivoting."""
    n = len(b)
    aug = [row[:] + [b[i]] for i, row in enumerate(a)]

    for col in range(n):
        pivot_row = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[pivot_row] = aug[pivot_row], aug[col]
        pivot = aug[col][col]
        if abs(pivot) < 1e-12:
            aug[col][col] = 1e-12
            pivot = 1e-12
        for j in range(col, n + 1):
            aug[col][j] /= pivot
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            if factor != 0.0:
                for j in range(col, n + 1):
                    aug[r][j] -= factor * aug[col][j]

    return [aug[i][n] for i in range(n)]


def _sigmoid(z: float) -> float:
    if z >= 35.0:
        return 1.0 - 1e-15
    if z <= -35.0:
        return 1e-15
    return 1.0 / (1.0 + math.exp(-z))


class LinearRegressionModel:
    """L2-regularized Ridge Linear Regression solved in closed form."""

    def __init__(self, alpha: float = 1.0) -> None:
        self.alpha = float(alpha)
        self.weights: List[float] = []
        self.intercept: float = 0.0
        self.is_fitted = False

    def fit(self, x: List[List[float]], y: Sequence[float]) -> "LinearRegressionModel":
        if not x:
            raise ValueError("Cannot fit LinearRegressionModel on empty dataset.")
        n_samples = len(x)
        n_features = len(x[0])
        dim = n_features + 1  # last index is intercept

        xtx = [[0.0] * dim for _ in range(dim)]
        xty = [0.0] * dim

        for row, target in zip(x, y):
            aug_row = list(row) + [1.0]
            t = float(target)
            for i in range(dim):
                xty[i] += aug_row[i] * t
                vi = aug_row[i]
                if vi != 0.0:
                    for j in range(dim):
                        xtx[i][j] += vi * aug_row[j]

        for i in range(n_features):
            xtx[i][i] += self.alpha

        theta = _solve_linear_system(xtx, xty)
        self.weights = theta[:n_features]
        self.intercept = theta[n_features]
        self.is_fitted = True
        return self

    def predict(self, x: List[List[float]]) -> List[float]:
        if not self.is_fitted:
            raise RuntimeError("LinearRegressionModel must be fitted before predict().")
        return [
            self.intercept + sum(w * v for w, v in zip(self.weights, row))
            for row in x
        ]


class LogisticRegressionModel:
    """L2-regularized binary Logistic Regression trained via batch gradient descent."""

    def __init__(
        self,
        learning_rate: float = 0.1,
        epochs: int = 600,
        l2_penalty: float = 0.05,
        balanced: bool = True,
    ) -> None:
        self.learning_rate = float(learning_rate)
        self.epochs = int(epochs)
        self.l2_penalty = float(l2_penalty)
        self.balanced = bool(balanced)
        self.weights: List[float] = []
        self.intercept: float = 0.0
        self.is_fitted = False

    def fit(self, x: List[List[float]], y: Sequence[int]) -> "LogisticRegressionModel":
        if not x:
            raise ValueError("Cannot fit LogisticRegressionModel on empty dataset.")
        n_samples = len(x)
        n_features = len(x[0])
        self.weights = [0.0] * n_features

        n_pos = sum(1 for val in y if int(val) == 1)
        n_neg = n_samples - n_pos
        if self.balanced and n_pos > 0 and n_neg > 0:
            w_pos = n_samples / (2.0 * n_pos)
            w_neg = n_samples / (2.0 * n_neg)
        else:
            w_pos = 1.0
            w_neg = 1.0

        # Initialize intercept to log-odds
        p_init = max(1e-4, min(1.0 - 1e-4, (n_pos / n_samples) if not self.balanced else 0.5))
        self.intercept = math.log(p_init / (1.0 - p_init))

        for _ in range(self.epochs):
            grad_w = [0.0] * n_features
            grad_b = 0.0
            total_w = 0.0
            for row, target in zip(x, y):
                yi = int(target)
                sw = w_pos if yi == 1 else w_neg
                total_w += sw
                logit = self.intercept + sum(w * v for w, v in zip(self.weights, row))
                prob = _sigmoid(logit)
                err = sw * (prob - yi)
                grad_b += err
                for j, v in enumerate(row):
                    if v != 0.0:
                        grad_w[j] += err * v

            denom = max(1.0, total_w)
            self.intercept -= self.learning_rate * (grad_b / denom)
            for j in range(n_features):
                reg = self.l2_penalty * self.weights[j]
                self.weights[j] -= self.learning_rate * ((grad_w[j] / denom) + reg)

        self.is_fitted = True
        return self

    def predict_proba(self, x: List[List[float]]) -> List[Tuple[float, float]]:
        if not self.is_fitted:
            raise RuntimeError("LogisticRegressionModel must be fitted before predict_proba().")
        probs: List[Tuple[float, float]] = []
        for row in x:
            logit = self.intercept + sum(w * v for w, v in zip(self.weights, row))
            p1 = _sigmoid(logit)
            probs.append((1.0 - p1, p1))
        return probs

    def predict(self, x: List[List[float]], threshold: float = 0.5) -> List[int]:
        return [1 if p1 >= threshold else 0 for _, p1 in self.predict_proba(x)]


@dataclass
class _TreeNode:
    feature_idx: Optional[int] = None
    threshold: Optional[float] = None
    left: Optional["_TreeNode"] = None
    right: Optional["_TreeNode"] = None
    value: float = 0.0
    prob_pos: float = 0.0


class _BaseCARTTree:
    """Single CART decision tree supporting regression (MSE) and classification (Gini)."""

    def __init__(
        self,
        task: str,
        max_depth: int,
        min_samples_leaf: int,
        max_features: int,
        rng: random.Random,
    ) -> None:
        self.task = task
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.max_features = max_features
        self.rng = rng
        self.root: Optional[_TreeNode] = None
        self.feature_importances: List[float] = []

    def fit(self, x: List[List[float]], y: List[float], sample_weights: Optional[List[float]] = None) -> None:
        n_features = len(x[0])
        self.feature_importances = [0.0] * n_features
        indices = list(range(len(x)))
        weights = sample_weights if sample_weights is not None else [1.0] * len(x)
        self.root = self._build(x, y, weights, indices, depth=0)

    def _impurity(self, y_vals: List[float], w_vals: List[float]) -> float:
        total_w = sum(w_vals)
        if total_w <= 0:
            return 0.0
        if self.task == "regression":
            mean_v = sum(y * w for y, w in zip(y_vals, w_vals)) / total_w
            return sum(w * ((y - mean_v) ** 2) for y, w in zip(y_vals, w_vals)) / total_w
        p1 = sum(w for y, w in zip(y_vals, w_vals) if y >= 0.5) / total_w
        p0 = 1.0 - p1
        return 1.0 - (p0 * p0 + p1 * p1)

    def _leaf_node(self, y_vals: List[float], w_vals: List[float]) -> _TreeNode:
        total_w = max(1e-12, sum(w_vals))
        if self.task == "regression":
            val = sum(y * w for y, w in zip(y_vals, w_vals)) / total_w
            return _TreeNode(value=val)
        prob_pos = sum(w for y, w in zip(y_vals, w_vals) if y >= 0.5) / total_w
        cls_val = 1.0 if prob_pos >= 0.5 else 0.0
        return _TreeNode(value=cls_val, prob_pos=prob_pos)

    def _build(
        self,
        x: List[List[float]],
        y: List[float],
        weights: List[float],
        indices: List[int],
        depth: int,
    ) -> _TreeNode:
        y_sub = [y[i] for i in indices]
        w_sub = [weights[i] for i in indices]
        if depth >= self.max_depth or len(indices) < 2 * self.min_samples_leaf or len(set(y_sub)) <= 1:
            return self._leaf_node(y_sub, w_sub)

        parent_imp = self._impurity(y_sub, w_sub)
        total_w = sum(w_sub)
        n_features = len(x[0])
        candidate_feats = self.rng.sample(range(n_features), min(self.max_features, n_features))

        best_gain = 0.0
        best_feat = None
        best_thresh = None
        best_left: List[int] = []
        best_right: List[int] = []

        for f_idx in candidate_feats:
            vals = sorted({x[i][f_idx] for i in indices})
            if len(vals) <= 1:
                continue
            thresholds = [(vals[k] + vals[k + 1]) / 2.0 for k in range(len(vals) - 1)]
            # Cap candidate thresholds on continuous columns for runtime speed
            if len(thresholds) > 24:
                step = len(thresholds) / 24.0
                thresholds = [thresholds[int(k * step)] for k in range(24)]

            for thresh in thresholds:
                left_idx = [i for i in indices if x[i][f_idx] <= thresh]
                right_idx = [i for i in indices if x[i][f_idx] > thresh]
                if len(left_idx) < self.min_samples_leaf or len(right_idx) < self.min_samples_leaf:
                    continue
                lw = [weights[i] for i in left_idx]
                rw = [weights[i] for i in right_idx]
                w_l = sum(lw)
                w_r = sum(rw)
                imp_l = self._impurity([y[i] for i in left_idx], lw)
                imp_r = self._impurity([y[i] for i in right_idx], rw)
                gain = total_w * parent_imp - (w_l * imp_l + w_r * imp_r)
                if gain > best_gain:
                    best_gain = gain
                    best_feat = f_idx
                    best_thresh = thresh
                    best_left = left_idx
                    best_right = right_idx

        if best_feat is None or best_thresh is None:
            return self._leaf_node(y_sub, w_sub)

        self.feature_importances[best_feat] += best_gain
        return _TreeNode(
            feature_idx=best_feat,
            threshold=best_thresh,
            left=self._build(x, y, weights, best_left, depth + 1),
            right=self._build(x, y, weights, best_right, depth + 1),
        )

    def predict_one(self, row: List[float]) -> _TreeNode:
        node = self.root
        while node is not None and node.feature_idx is not None and node.threshold is not None:
            if row[node.feature_idx] <= node.threshold:
                node = node.left
            else:
                node = node.right
        if node is None:
            raise RuntimeError("Tree is empty.")
        return node


class RandomForestRegressorModel:
    """Bagged ensemble of CART regression trees."""

    def __init__(
        self,
        n_estimators: int = 40,
        max_depth: int = 6,
        min_samples_leaf: int = 2,
        random_seed: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.random_seed = random_seed
        self.trees: List[_BaseCARTTree] = []
        self.feature_importances_: List[float] = []
        self.is_fitted = False

    def fit(self, x: List[List[float]], y: Sequence[float]) -> "RandomForestRegressorModel":
        if not x:
            raise ValueError("Cannot fit RandomForestRegressorModel on empty dataset.")
        n_samples = len(x)
        n_features = len(x[0])
        max_feats = max(1, int(0.7 * n_features))
        rng = random.Random(self.random_seed)

        self.trees = []
        agg_imp = [0.0] * n_features
        y_floats = [float(v) for v in y]

        for t_idx in range(self.n_estimators):
            sample_indices = [rng.randrange(n_samples) for _ in range(n_samples)]
            x_boot = [x[i] for i in sample_indices]
            y_boot = [y_floats[i] for i in sample_indices]
            tree = _BaseCARTTree(
                task="regression",
                max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf,
                max_features=max_feats,
                rng=random.Random(self.random_seed + t_idx + 1),
            )
            tree.fit(x_boot, y_boot)
            self.trees.append(tree)
            for j, imp in enumerate(tree.feature_importances):
                agg_imp[j] += imp

        total_imp = sum(agg_imp)
        self.feature_importances_ = [v / total_imp if total_imp > 0 else 0.0 for v in agg_imp]
        self.is_fitted = True
        return self

    def predict(self, x: List[List[float]]) -> List[float]:
        if not self.is_fitted:
            raise RuntimeError("RandomForestRegressorModel must be fitted before predict().")
        preds: List[float] = []
        for row in x:
            vals = [tree.predict_one(row).value for tree in self.trees]
            preds.append(sum(vals) / len(vals))
        return preds


class RandomForestClassifierModel:
    """Bagged ensemble of CART classification trees with balanced class weighting."""

    def __init__(
        self,
        n_estimators: int = 40,
        max_depth: int = 6,
        min_samples_leaf: int = 2,
        random_seed: int = 42,
        balanced: bool = True,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.random_seed = random_seed
        self.balanced = balanced
        self.trees: List[_BaseCARTTree] = []
        self.feature_importances_: List[float] = []
        self.is_fitted = False

    def fit(self, x: List[List[float]], y: Sequence[int]) -> "RandomForestClassifierModel":
        if not x:
            raise ValueError("Cannot fit RandomForestClassifierModel on empty dataset.")
        n_samples = len(x)
        n_features = len(x[0])
        max_feats = max(1, int(math.sqrt(n_features)))
        rng = random.Random(self.random_seed)

        y_ints = [float(int(v)) for v in y]
        n_pos = sum(1 for v in y_ints if v >= 0.5)
        n_neg = n_samples - n_pos
        if self.balanced and n_pos > 0 and n_neg > 0:
            w_pos = n_samples / (2.0 * n_pos)
            w_neg = n_samples / (2.0 * n_neg)
            base_weights = [w_pos if v >= 0.5 else w_neg for v in y_ints]
        else:
            base_weights = [1.0] * n_samples

        self.trees = []
        agg_imp = [0.0] * n_features
        for t_idx in range(self.n_estimators):
            sample_indices = [rng.randrange(n_samples) for _ in range(n_samples)]
            x_boot = [x[i] for i in sample_indices]
            y_boot = [y_ints[i] for i in sample_indices]
            w_boot = [base_weights[i] for i in sample_indices]
            tree = _BaseCARTTree(
                task="classification",
                max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf,
                max_features=max_feats,
                rng=random.Random(self.random_seed + t_idx + 1),
            )
            tree.fit(x_boot, y_boot, sample_weights=w_boot)
            self.trees.append(tree)
            for j, imp in enumerate(tree.feature_importances):
                agg_imp[j] += imp

        total_imp = sum(agg_imp)
        self.feature_importances_ = [v / total_imp if total_imp > 0 else 0.0 for v in agg_imp]
        self.is_fitted = True
        return self

    def predict_proba(self, x: List[List[float]]) -> List[Tuple[float, float]]:
        if not self.is_fitted:
            raise RuntimeError("RandomForestClassifierModel must be fitted before predict_proba().")
        probs: List[Tuple[float, float]] = []
        for row in x:
            p1 = sum(tree.predict_one(row).prob_pos for tree in self.trees) / len(self.trees)
            probs.append((1.0 - p1, p1))
        return probs

    def predict(self, x: List[List[float]], threshold: float = 0.5) -> List[int]:
        return [1 if p1 >= threshold else 0 for _, p1 in self.predict_proba(x)]
