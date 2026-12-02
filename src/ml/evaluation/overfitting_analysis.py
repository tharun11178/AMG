"""Multi-metric overfitting, underfitting, and generalization diagnosis."""

from typing import Any, Dict, Optional


def analyze_regression_generalization(
    metrics_by_split: Dict[str, Dict[str, Any]],
    cv_summary: Dict[str, Any],
) -> Dict[str, Any]:
    """Diagnose generalization using Train/Val/Test gaps and CV fold variance."""
    tr = metrics_by_split["train"]
    va = metrics_by_split["validation"]
    te = metrics_by_split["test"]

    mae_gap_val = round(va["mae"] - tr["mae"], 4)
    mae_gap_test = round(te["mae"] - tr["mae"], 4)
    rmse_gap_val = round(va["rmse"] - tr["rmse"], 4)
    rmse_gap_test = round(te["rmse"] - tr["rmse"], 4)
    r2_drop_val = round(tr["r2"] - va["r2"], 4)
    r2_drop_test = round(tr["r2"] - te["r2"], 4)

    mae_ratio_val = round(va["mae"] / max(1e-9, tr["mae"]), 3)
    mae_ratio_test = round(te["mae"] / max(1e-9, tr["mae"]), 3)

    cv_r2_mean = cv_summary["r2"]["mean"]
    cv_r2_std = cv_summary["r2"]["std"]
    cv_mae_mean = cv_summary["mae"]["mean"]
    cv_mae_std = cv_summary["mae"]["std"]

    # Multi-metric diagnostic criteria
    if tr["r2"] < 0.65 and te["r2"] < 0.65:
        status = "underfitting"
        notes = "Low R2 across both training and unseen scenarios indicates high bias / underfitting."
    elif (mae_ratio_val >= 2.2 or r2_drop_val >= 0.12) and (mae_ratio_test >= 1.5 or (cv_r2_std is not None and cv_r2_std >= 0.12)):
        status = "moderate_overfitting_variance"
        notes = (
            f"Substantially lower training error (Train R2={tr['r2']}) relative to Validation (R2={va['r2']}) "
            f"and Test (R2={te['r2']}), with MAE inflating {mae_ratio_val}x on validation and CV R2 std={cv_r2_std}."
        )
    elif r2_drop_val >= 0.10 or mae_ratio_val >= 1.9:
        status = "mild_validation_gap_stable_test"
        notes = (
            f"Noticeable error increase on small Validation split (Val R2={va['r2']}, Train R2={tr['r2']}), "
            f"while Test generalization remains strong (Test R2={te['r2']}); partially driven by scenario heterogeneity."
        )
    else:
        status = "well_generalized"
        notes = (
            f"Consistent performance across Train (R2={tr['r2']}), Val (R2={va['r2']}), Test (R2={te['r2']}), "
            f"and CV (mean R2={cv_r2_mean}, std={cv_r2_std})."
        )

    return {
        "status": status,
        "diagnosis": notes,
        "train_val_test_comparison": {
            "train_mae": tr["mae"],
            "val_mae": va["mae"],
            "test_mae": te["mae"],
            "train_rmse": tr["rmse"],
            "val_rmse": va["rmse"],
            "test_rmse": te["rmse"],
            "train_r2": tr["r2"],
            "val_r2": va["r2"],
            "test_r2": te["r2"],
            "cv_mae_mean": cv_mae_mean,
            "cv_mae_std": cv_mae_std,
            "cv_r2_mean": cv_r2_mean,
            "cv_r2_std": cv_r2_std,
        },
        "gaps": {
            "mae_val_minus_train": mae_gap_val,
            "mae_test_minus_train": mae_gap_test,
            "rmse_val_minus_train": rmse_gap_val,
            "rmse_test_minus_train": rmse_gap_test,
            "r2_train_minus_val": r2_drop_val,
            "r2_train_minus_test": r2_drop_test,
            "mae_ratio_val_over_train": mae_ratio_val,
            "mae_ratio_test_over_train": mae_ratio_test,
        },
    }


def analyze_classification_generalization(
    metrics_by_split: Dict[str, Dict[str, Any]],
    cv_summary: Dict[str, Any],
) -> Dict[str, Any]:
    """Diagnose classification overfitting, threshold collapse, and minority-class scarcity."""
    tr = metrics_by_split["train"]
    va = metrics_by_split["validation"]
    te = metrics_by_split["test"]

    tr_auc: Optional[float] = tr.get("roc_auc")
    te_auc: Optional[float] = te.get("roc_auc")
    auc_drop = round(tr_auc - te_auc, 4) if (tr_auc is not None and te_auc is not None) else None
    f1_drop_test = round(tr["f1_score"] - te["f1_score"], 4)

    if tr["f1_score"] >= 0.70 and te["f1_score"] == 0.0 and (auc_drop is not None and auc_drop >= 0.35):
        status = "severe_minority_overfitting"
        notes = (
            f"Near-perfect training separation (Train F1={tr['f1_score']}, ROC-AUC={tr_auc}) collapses on unseen Test "
            f"(Test F1={te['f1_score']}, ROC-AUC={te_auc}), showing memorization of the {tr['support_positive']} positive training rows."
        )
    elif te["f1_score"] == 0.0 and te["recall"] == 0.0:
        status = "positive_class_threshold_collapse_under_scarcity"
        notes = (
            f"Retains partial probability ranking (Test ROC-AUC={te_auc}), yet zero Test positive hits at threshold 0.5 "
            f"(Recall=0.0, Precision=0.0) due to extreme positive scarcity ({tr['support_positive']} train defects, "
            f"{va['support_positive']} val defects, {te['support_positive']} test defects)."
        )
    elif f1_drop_test > 0.25:
        status = "moderate_overfitting"
        notes = f"F1 drops by {f1_drop_test} from Train to Test."
    else:
        status = "reasonably_generalized"
        notes = f"Balanced Train ({tr['f1_score']}) and Test ({te['f1_score']}) classification F1."

    return {
        "status": status,
        "diagnosis": notes,
        "train_val_test_comparison": {
            "train_accuracy": tr["accuracy"],
            "val_accuracy": va["accuracy"],
            "test_accuracy": te["accuracy"],
            "train_precision": tr["precision"],
            "val_precision": va["precision"],
            "test_precision": te["precision"],
            "train_recall": tr["recall"],
            "val_recall": va["recall"],
            "test_recall": te["recall"],
            "train_f1": tr["f1_score"],
            "val_f1": va["f1_score"],
            "test_f1": te["f1_score"],
            "train_roc_auc": tr_auc,
            "val_roc_auc": va.get("roc_auc"),
            "test_roc_auc": te_auc,
            "test_pr_auc": te.get("pr_auc"),
            "cv_roc_auc_mean": cv_summary["roc_auc"]["mean"],
            "cv_f1_mean": cv_summary["f1_score"]["mean"],
        },
        "gaps": {
            "f1_train_minus_test": f1_drop_test,
            "roc_auc_train_minus_test": auc_drop,
        },
    }
