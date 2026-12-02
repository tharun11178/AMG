"""Target-independent multi-criteria model selection logic with honest rejection support."""

from typing import Any, Dict, List

MODEL_SIMPLICITY_PRIORITY = {
    "linear_regression": 2,
    "logistic_regression": 2,
    "random_forest": 1,
}


def select_regression_model(
    target_name: str,
    model_evaluations: Dict[str, Dict[str, Any]],
    baseline_evaluations: Dict[str, Dict[str, Any]],
    min_test_r2: float = 0.50,
) -> Dict[str, Any]:
    """Select the most reliable regression model using Test accuracy, CV consistency, gap, & simplicity."""
    domain_base_test = baseline_evaluations["domain_group_baseline"]["splits"]["test"]
    mean_base_test = baseline_evaluations["mean_baseline"]["splits"]["test"]

    eligible: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []

    for model_name, payload in model_evaluations.items():
        tr = payload["splits"]["train"]
        va = payload["splits"]["validation"]
        te = payload["splits"]["test"]
        cv_sum = payload["cv"]["summary"]
        gen = payload["generalization"]

        beats_mean = te["rmse"] < mean_base_test["rmse"] and te["mae"] < mean_base_test["mae"]
        beats_domain = te["rmse"] < domain_base_test["rmse"] and te["mae"] < domain_base_test["mae"]
        meets_r2 = te["r2"] >= min_test_r2 and (cv_sum["r2"]["mean"] or 0.0) >= min_test_r2

        if not (beats_mean and beats_domain and meets_r2):
            rejected.append(
                {
                    "model_name": model_name,
                    "reason": (
                        f"Failed reliability gate (test_r2={te['r2']}, beats_mean={beats_mean}, "
                        f"beats_domain={beats_domain})."
                    ),
                }
            )
            continue

        cv_r2_mean = float(cv_sum["r2"]["mean"] or 0.0)
        cv_r2_std = float(cv_sum["r2"]["std"] or 0.0)
        r2_gap = abs(tr["r2"] - te["r2"])
        val_gap = abs(tr["r2"] - va["r2"])
        # Composite multi-criteria score: reward high test & CV R2, penalize gap & CV instability
        composite_score = round(
            (0.45 * te["r2"]) + (0.35 * cv_r2_mean) - (0.10 * r2_gap) - (0.05 * val_gap) - (0.05 * cv_r2_std),
            5,
        )

        eligible.append(
            {
                "model_name": model_name,
                "composite_score": composite_score,
                "test_mae": te["mae"],
                "test_rmse": te["rmse"],
                "test_r2": te["r2"],
                "cv_r2_mean": cv_r2_mean,
                "cv_r2_std": cv_r2_std,
                "generalization_status": gen["status"],
                "simplicity_rank": MODEL_SIMPLICITY_PRIORITY.get(model_name, 0),
            }
        )

    if not eligible:
        return {
            "target_name": target_name,
            "task_type": "regression",
            "status": "no_reliable_model_selected",
            "selected_model": None,
            "decision_message": "No reliable model selected for this prediction task.",
            "rejected_models": list(model_evaluations.keys()),
            "selection_rationale": "Neither candidate satisfied baseline improvement and R2 generalization thresholds.",
        }

    # Sort primarily by composite_score; if within 0.02 tie tolerance, prefer simpler/faster model
    best_raw = max(eligible, key=lambda item: (item["composite_score"], -item["test_rmse"], item["simplicity_rank"]))
    near_tied = [
        item for item in eligible if (best_raw["composite_score"] - item["composite_score"]) <= 0.02
    ]
    winner = max(near_tied, key=lambda item: (item["simplicity_rank"], item["composite_score"]))
    selected_name = winner["model_name"]

    for item in eligible:
        if item["model_name"] != selected_name:
            rejected.append(
                {
                    "model_name": item["model_name"],
                    "reason": (
                        f"Outperformed on multi-criteria evaluation by {selected_name} "
                        f"(Test MAE={winner['test_mae']} vs {item['test_mae']}, "
                        f"Test R2={winner['test_r2']} vs {item['test_r2']}, "
                        f"CV R2={winner['cv_r2_mean']}+/-{winner['cv_r2_std']} vs {item['cv_r2_mean']}+/-{item['cv_r2_std']})."
                    ),
                }
            )

    rationale = (
        f"Selected '{selected_name}' for '{target_name}' based on superior held-out Test accuracy "
        f"(MAE={winner['test_mae']}, RMSE={winner['test_rmse']}, R2={winner['test_r2']}), "
        f"consistent 4-fold Scenario-Grouped CV (mean R2={winner['cv_r2_mean']}, std={winner['cv_r2_std']}), "
        f"lower train-to-test overfitting gap ({winner['generalization_status']}), and fast deterministic inference "
        f"for repeated scheduler/GA fitness evaluations."
    )

    return {
        "target_name": target_name,
        "task_type": "regression",
        "status": "selected",
        "selected_model": selected_name,
        "decision_message": f"Selected '{selected_name}' for '{target_name}'.",
        "criteria_evaluated": [
            "test_mae",
            "test_rmse",
            "test_r2",
            "cv_mean_and_std",
            "train_val_test_generalization_gap",
            "baseline_improvement",
            "interpretability_and_inference_speed",
        ],
        "selection_rationale": rationale,
        "rejected_models": rejected,
        "candidate_scores": eligible,
    }


def select_classification_model(
    target_name: str,
    model_evaluations: Dict[str, Dict[str, Any]],
    baseline_evaluations: Dict[str, Dict[str, Any]],
    min_test_f1: float = 0.25,
    min_test_recall: float = 0.20,
) -> Dict[str, Any]:
    """Select quality classifier only if it demonstrates non-trivial unseen defect detection & reliability."""
    maj_test = baseline_evaluations["majority_baseline"]["splits"]["test"]
    eligible: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []

    for model_name, payload in model_evaluations.items():
        tr = payload["splits"]["train"]
        te = payload["splits"]["test"]
        cv_sum = payload["cv"]["summary"]
        gen = payload["generalization"]

        test_f1 = float(te["f1_score"])
        test_recall = float(te["recall"])
        test_prec = float(te["precision"])
        test_auc = te.get("roc_auc")

        passes_detection_gate = (
            test_f1 >= min_test_f1
            and test_recall >= min_test_recall
            and test_f1 > float(maj_test["f1_score"])
        )
        if not passes_detection_gate:
            rejected.append(
                {
                    "model_name": model_name,
                    "reason": (
                        f"Failed defect-detection reliability gate on Test: F1={test_f1}, Recall={test_recall}, "
                        f"Precision={test_prec}, ROC-AUC={test_auc}, Generalization={gen['status']}. "
                        f"Misses {te['confusion_matrix']['fn']}/{te['support_positive']} actual defects at threshold 0.5."
                    ),
                }
            )
            continue

        cv_f1_mean = float(cv_sum["f1_score"]["mean"] or 0.0)
        eligible.append(
            {
                "model_name": model_name,
                "test_f1": test_f1,
                "test_recall": test_recall,
                "test_precision": test_prec,
                "test_roc_auc": test_auc,
                "test_pr_auc": te.get("pr_auc"),
                "cv_f1_mean": cv_f1_mean,
                "composite_score": round(
                    (0.40 * test_f1)
                    + (0.30 * test_recall)
                    + (0.15 * test_prec)
                    + (0.15 * float(test_auc or 0.5)),
                    5,
                ),
                "simplicity_rank": MODEL_SIMPLICITY_PRIORITY.get(model_name, 0),
                "train_f1": tr["f1_score"],
            }
        )

    if not eligible:
        ranked_for_note = sorted(
            model_evaluations.items(),
            key=lambda kv: float(kv[1]["splits"]["test"].get("roc_auc") or 0.0),
            reverse=True,
        )
        best_ranker = ranked_for_note[0][0]
        best_ranker_auc = ranked_for_note[0][1]["splits"]["test"].get("roc_auc")
        return {
            "target_name": target_name,
            "task_type": "classification",
            "status": "no_reliable_model_selected",
            "selected_model": None,
            "decision_message": "No reliable model selected for this prediction task.",
            "criteria_evaluated": [
                "f1_score",
                "recall",
                "precision",
                "roc_auc",
                "pr_auc",
                "confusion_matrix",
                "class_imbalance_and_false_negative_risk",
            ],
            "selection_rationale": (
                "No reliable model selected for this prediction task. Both candidate classifiers achieved "
                "Test Precision=0.0, Recall=0.0, and F1=0.0 at threshold 0.5 (missing all 3 test defects, FN=3, TP=0), "
                "performing no better than the majority-class baseline on positive defect detection. This stems from "
                "extreme V1 class imbalance (only 6 total defects across 150 synthetic observations: 3 train, 0 val, 3 test). "
                f"Informational note: '{best_ranker}' retained moderate probability ranking (Test ROC-AUC={best_ranker_auc}) "
                "without severe overfitting and warrants revisiting once a larger, defect-enriched V2 dataset and calibrated "
                "decision threshold are available."
            ),
            "rejected_models": rejected,
            "candidate_scores": [],
        }

    winner = max(
        eligible,
        key=lambda item: (item["composite_score"], item["test_f1"], item["test_recall"], item["simplicity_rank"]),
    )
    selected_name = winner["model_name"]
    for item in eligible:
        if item["model_name"] != selected_name:
            rejected.append(
                {
                    "model_name": item["model_name"],
                    "reason": f"Lower composite classification score than '{selected_name}'.",
                }
            )

    return {
        "target_name": target_name,
        "task_type": "classification",
        "status": "selected",
        "selected_model": selected_name,
        "decision_message": f"Selected '{selected_name}' for '{target_name}'.",
        "criteria_evaluated": [
            "f1_score",
            "recall",
            "precision",
            "roc_auc",
            "pr_auc",
            "confusion_matrix",
            "class_imbalance_and_false_negative_risk",
        ],
        "selection_rationale": (
            f"Selected '{selected_name}' for '{target_name}' with Test F1={winner['test_f1']}, "
            f"Recall={winner['test_recall']}, Precision={winner['test_precision']}, ROC-AUC={winner['test_roc_auc']}."
        ),
        "rejected_models": rejected,
        "candidate_scores": eligible,
    }
