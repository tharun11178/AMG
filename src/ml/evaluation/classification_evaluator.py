"""Phase 10 comprehensive binary classification evaluator (ROC-AUC, PR-AUC, imbalance stats)."""

from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ml.evaluation.classification_metrics import _compute_roc_auc


def compute_roc_curve_points(
    y_true: Sequence[int],
    y_probs: Sequence[float],
) -> List[Dict[str, float]]:
    """Compute sorted ROC (FPR, TPR) curve coordinates; empty if single-class."""
    classes = set(int(y) for y in y_true)
    if len(classes) < 2:
        return []

    n_pos = sum(1 for y in y_true if int(y) == 1)
    n_neg = len(y_true) - n_pos
    pairs = sorted(zip(y_probs, y_true), key=lambda x: -float(x[0]))

    points: List[Dict[str, float]] = [{"fpr": 0.0, "tpr": 0.0, "threshold": 1.0}]
    tp = 0
    fp = 0
    for prob, yt in pairs:
        if int(yt) == 1:
            tp += 1
        else:
            fp += 1
        points.append(
            {
                "fpr": round(fp / n_neg, 4),
                "tpr": round(tp / n_pos, 4),
                "threshold": round(float(prob), 4),
            }
        )
    return points


def compute_pr_curve_and_auc(
    y_true: Sequence[int],
    y_probs: Sequence[float],
) -> Tuple[List[Dict[str, float]], Optional[float]]:
    """Compute Precision-Recall curve points and step-wise Average Precision (PR-AUC)."""
    n_pos = sum(1 for y in y_true if int(y) == 1)
    if n_pos == 0 or len(set(int(y) for y in y_true)) < 2:
        return [], None

    pairs = sorted(zip(y_probs, y_true), key=lambda x: -float(x[0]))
    tp = 0
    fp = 0
    prev_recall = 0.0
    pr_auc = 0.0
    points: List[Dict[str, float]] = [{"recall": 0.0, "precision": 1.0, "threshold": 1.0}]

    for prob, yt in pairs:
        if int(yt) == 1:
            tp += 1
        else:
            fp += 1
        recall = tp / n_pos
        precision = tp / (tp + fp)
        pr_auc += (recall - prev_recall) * precision
        prev_recall = recall
        points.append(
            {
                "recall": round(recall, 4),
                "precision": round(precision, 4),
                "threshold": round(float(prob), 4),
            }
        )

    return points, round(pr_auc, 4)


def evaluate_classification(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    y_prob_pos: Optional[Sequence[float]] = None,
) -> Dict[str, Any]:
    """Compute Accuracy, Precision, Recall, F1, Confusion Matrix, ROC-AUC, PR-AUC & imbalance context."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true and y_pred must have equal non-zero length.")

    tp = sum(1 for yt, yp in zip(y_true, y_pred) if int(yt) == 1 and int(yp) == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if int(yt) == 0 and int(yp) == 0)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if int(yt) == 0 and int(yp) == 1)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if int(yt) == 1 and int(yp) == 0)

    total = len(y_true)
    accuracy = (tp + tn) / total
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0

    roc_auc = _compute_roc_auc(y_true, y_prob_pos) if y_prob_pos is not None else None
    roc_curve = compute_roc_curve_points(y_true, y_prob_pos) if y_prob_pos is not None else []
    pr_curve, pr_auc = compute_pr_curve_and_auc(y_true, y_prob_pos) if y_prob_pos is not None else ([], None)

    support_pos = tp + fn
    support_neg = tn + fp
    defect_rate = support_pos / total

    return {
        "n": total,
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "specificity": round(specificity, 4),
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "support_positive": support_pos,
        "support_negative": support_neg,
        "positive_rate": round(defect_rate, 4),
        "roc_curve": roc_curve,
        "pr_curve": pr_curve,
        "error_cost_implications": {
            "false_negative_impact": "High operational cost: undetected defective operation proceeds downstream, risking rework, scrap, or customer rejection.",
            "false_positive_impact": "Moderate operational cost: acceptable operation triggers unnecessary quality inspection or conservative machine reassignment.",
        },
    }
