"""Classification evaluation metrics (Accuracy, Precision, Recall, F1, Confusion Matrix, ROC-AUC)."""

from typing import Any, Dict, Optional, Sequence


def _compute_roc_auc(y_true: Sequence[int], y_probs: Sequence[float]) -> Optional[float]:
    """Compute ROC-AUC via rank/trapezoidal rule; returns None if only one class present."""
    classes = set(int(y) for y in y_true)
    if len(classes) < 2:
        return None

    pairs = sorted(zip(y_probs, y_true), key=lambda x: -x[0])
    n_pos = sum(1 for y in y_true if int(y) == 1)
    n_neg = len(y_true) - n_pos

    tp = 0
    fp = 0
    prev_tpr = 0.0
    prev_fpr = 0.0
    auc = 0.0
    for _, yt in pairs:
        if int(yt) == 1:
            tp += 1
        else:
            fp += 1
        tpr = tp / n_pos
        fpr = fp / n_neg
        auc += (fpr - prev_fpr) * (tpr + prev_tpr) / 2.0
        prev_tpr = tpr
        prev_fpr = fpr
    return round(auc, 4)


def compute_classification_metrics(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    y_prob_pos: Optional[Sequence[float]] = None,
) -> Dict[str, Any]:
    """Compute Accuracy, Precision, Recall, F1, Confusion Matrix, and optional ROC-AUC."""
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
    roc_auc = _compute_roc_auc(y_true, y_prob_pos) if y_prob_pos is not None else None

    return {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "roc_auc": roc_auc,
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "support_positive": tp + fn,
        "support_negative": tn + fp,
    }
