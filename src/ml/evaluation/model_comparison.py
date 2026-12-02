"""Structured model comparison tables (candidates vs simple baselines across splits & CV)."""

from typing import Any, Dict


def build_regression_comparison(
    target_name: str,
    model_evaluations: Dict[str, Dict[str, Any]],
    baseline_evaluations: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Assemble standardized comparison metrics and baseline improvements for a regression target."""
    mean_test_mae = baseline_evaluations["mean_baseline"]["splits"]["test"]["mae"]
    mean_test_rmse = baseline_evaluations["mean_baseline"]["splits"]["test"]["rmse"]
    domain_test_mae = baseline_evaluations["domain_group_baseline"]["splits"]["test"]["mae"]
    domain_test_rmse = baseline_evaluations["domain_group_baseline"]["splits"]["test"]["rmse"]

    rows = []
    for name, payload in {**baseline_evaluations, **model_evaluations}.items():
        splits = payload["splits"]
        cv_sum = payload["cv"]["summary"]
        test_mae = splits["test"]["mae"]
        test_rmse = splits["test"]["rmse"]

        imp_vs_mean_mae = round(100.0 * (mean_test_mae - test_mae) / max(1e-9, mean_test_mae), 2)
        imp_vs_domain_mae = round(100.0 * (domain_test_mae - test_mae) / max(1e-9, domain_test_mae), 2)
        imp_vs_mean_rmse = round(100.0 * (mean_test_rmse - test_rmse) / max(1e-9, mean_test_rmse), 2)
        imp_vs_domain_rmse = round(100.0 * (domain_test_rmse - test_rmse) / max(1e-9, domain_test_rmse), 2)

        rows.append(
            {
                "name": name,
                "category": "baseline" if name in baseline_evaluations else "ml_candidate",
                "train_mae": splits["train"]["mae"],
                "val_mae": splits["validation"]["mae"],
                "test_mae": test_mae,
                "train_rmse": splits["train"]["rmse"],
                "val_rmse": splits["validation"]["rmse"],
                "test_rmse": test_rmse,
                "train_r2": splits["train"]["r2"],
                "val_r2": splits["validation"]["r2"],
                "test_r2": splits["test"]["r2"],
                "test_median_ae": splits["test"]["median_ae"],
                "test_mape_pct": splits["test"]["mape_pct"],
                "test_mape_valid": splits["test"]["mape_valid"],
                "cv_mae_mean": cv_sum["mae"]["mean"],
                "cv_mae_std": cv_sum["mae"]["std"],
                "cv_rmse_mean": cv_sum["rmse"]["mean"],
                "cv_r2_mean": cv_sum["r2"]["mean"],
                "cv_r2_std": cv_sum["r2"]["std"],
                "mae_improvement_vs_mean_pct": imp_vs_mean_mae,
                "mae_improvement_vs_domain_pct": imp_vs_domain_mae,
                "rmse_improvement_vs_mean_pct": imp_vs_mean_rmse,
                "rmse_improvement_vs_domain_pct": imp_vs_domain_rmse,
            }
        )

    return {
        "target_name": target_name,
        "task_type": "regression",
        "comparison_rows": rows,
    }


def build_classification_comparison(
    target_name: str,
    model_evaluations: Dict[str, Dict[str, Any]],
    baseline_evaluations: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Assemble standardized classification comparison metrics against majority baseline."""
    rows = []
    for name, payload in {**baseline_evaluations, **model_evaluations}.items():
        splits = payload["splits"]
        cv_sum = payload["cv"]["summary"]
        rows.append(
            {
                "name": name,
                "category": "baseline" if name in baseline_evaluations else "ml_candidate",
                "train_accuracy": splits["train"]["accuracy"],
                "val_accuracy": splits["validation"]["accuracy"],
                "test_accuracy": splits["test"]["accuracy"],
                "train_precision": splits["train"]["precision"],
                "test_precision": splits["test"]["precision"],
                "train_recall": splits["train"]["recall"],
                "test_recall": splits["test"]["recall"],
                "train_f1": splits["train"]["f1_score"],
                "val_f1": splits["validation"]["f1_score"],
                "test_f1": splits["test"]["f1_score"],
                "train_roc_auc": splits["train"].get("roc_auc"),
                "val_roc_auc": splits["validation"].get("roc_auc"),
                "test_roc_auc": splits["test"].get("roc_auc"),
                "test_pr_auc": splits["test"].get("pr_auc"),
                "test_confusion_matrix": splits["test"]["confusion_matrix"],
                "cv_f1_mean": cv_sum["f1_score"]["mean"],
                "cv_f1_std": cv_sum["f1_score"]["std"],
                "cv_roc_auc_mean": cv_sum["roc_auc"]["mean"],
                "cv_roc_auc_std": cv_sum["roc_auc"]["std"],
            }
        )

    return {
        "target_name": target_name,
        "task_type": "classification",
        "comparison_rows": rows,
    }
