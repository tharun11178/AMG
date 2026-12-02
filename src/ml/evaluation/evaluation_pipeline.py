"""End-to-end Phase 10 Model Evaluation, Cross-Validation, Error Analysis & Selection Pipeline."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Callable, Dict, List

from src.ml.config.ml_config import MLConfig, TARGET_DEFINITIONS
from src.ml.evaluation.baseline_models import (
    DomainProcessGroupBaseline,
    MajorityClassBaseline,
    MeanRegressorBaseline,
    MedianRegressorBaseline,
)
from src.ml.evaluation.classification_evaluator import evaluate_classification
from src.ml.evaluation.cross_validation import run_scenario_group_cv
from src.ml.evaluation.error_analysis import analyze_errors_by_category
from src.ml.evaluation.evaluation_visualization import (
    save_actual_vs_predicted_svg,
    save_confusion_matrix_svg,
    save_grouped_bar_chart_svg,
    save_residual_distribution_svg,
    save_residual_vs_predicted_svg,
    save_roc_pr_curves_svg,
)
from src.ml.evaluation.model_comparison import (
    build_classification_comparison,
    build_regression_comparison,
)
from src.ml.evaluation.model_selection import (
    select_classification_model,
    select_regression_model,
)
from src.ml.evaluation.overfitting_analysis import (
    analyze_classification_generalization,
    analyze_regression_generalization,
)
from src.ml.evaluation.regression_evaluator import evaluate_regression
from src.ml.evaluation.residual_analysis import analyze_regression_residuals
from src.ml.models.cost_model import build_cost_models
from src.ml.models.energy_model import build_energy_models
from src.ml.models.processing_time_model import build_processing_time_models
from src.ml.models.quality_model import build_quality_models
from src.ml.prediction.prediction_service import PredictionService
from src.ml.preprocessing.data_loader import load_enriched_observations, split_by_scenario
from src.ml.preprocessing.feature_selector import select_features_and_target, validate_no_data_leakage
from src.ml.training.model_registry import (
    load_model_artifacts,
    save_no_reliable_model_status,
    save_selected_model_bundle,
    write_model_registry,
)

TARGET_TO_FOLDER: Dict[str, str] = {
    "processing_time": "processing_time",
    "cost": "cost",
    "energy_kwh": "energy",
    "quality_label": "quality",
}


def _model_factory_map(config: MLConfig) -> Dict[str, Dict[str, Callable[[], Any]]]:
    return {
        "processing_time": {
            "linear_regression": lambda: build_processing_time_models(config)["linear_regression"],
            "random_forest": lambda: build_processing_time_models(config)["random_forest"],
        },
        "cost": {
            "linear_regression": lambda: build_cost_models(config)["linear_regression"],
            "random_forest": lambda: build_cost_models(config)["random_forest"],
        },
        "energy_kwh": {
            "linear_regression": lambda: build_energy_models(config)["linear_regression"],
            "random_forest": lambda: build_energy_models(config)["random_forest"],
        },
        "quality_label": {
            "logistic_regression": lambda: build_quality_models(config)["logistic_regression"],
            "random_forest": lambda: build_quality_models(config)["random_forest"],
        },
    }


def _evaluate_loaded_model_splits(
    model: Any,
    preprocessor: Any,
    target_name: str,
    task_type: str,
    train_rows: List[Dict[str, Any]],
    val_rows: List[Dict[str, Any]],
    test_rows: List[Dict[str, Any]],
) -> Dict[str, Any]:
    split_map = {"train": train_rows, "validation": val_rows, "test": test_rows}
    metrics_out: Dict[str, Any] = {}
    raw_test_preds: List[Any] = []
    raw_test_probs: List[float] = []
    raw_test_y: List[Any] = []
    raw_test_x: List[Dict[str, Any]] = []

    for split_name, rows in split_map.items():
        x_raw, y_true, _ = select_features_and_target(rows, target_name)
        x_mat = preprocessor.transform(x_raw)
        preds = model.predict(x_mat)
        if task_type == "regression":
            near_zero = 1.0 if target_name == "energy_kwh" else 0.5
            metrics_out[split_name] = evaluate_regression(y_true, preds, near_zero_threshold=near_zero)
        else:
            probs = [p[1] for p in model.predict_proba(x_mat)]
            metrics_out[split_name] = evaluate_classification(y_true, preds, probs)
            if split_name == "test":
                raw_test_probs = probs
        if split_name == "test":
            raw_test_preds = list(preds)
            raw_test_y = list(y_true)
            raw_test_x = list(rows)

    return {
        "metrics": metrics_out,
        "test_rows": raw_test_x,
        "y_test": raw_test_y,
        "test_preds": raw_test_preds,
        "test_probs": raw_test_probs,
    }


def run_evaluation_pipeline(
    config: MLConfig,
    phase10_reports_dir: Path = Path("artifacts/ml_reports/phase10"),
    selected_root: Path = Path("artifacts/ml_models/selected"),
    registry_path: Path = Path("artifacts/ml_models/model_registry.json"),
    n_cv_splits: int = 4,
) -> Dict[str, Any]:
    """Execute full Phase 10 evaluation, CV, error/residual analysis, selection, & visualization."""
    phase10_reports_dir.mkdir(parents=True, exist_ok=True)
    selected_root.mkdir(parents=True, exist_ok=True)
    eval_ts = datetime.now(timezone.utc).isoformat()

    rows = load_enriched_observations(processed_dir=config.processed_dir, schema_dir=config.schema_dir)
    train_rows, val_rows, test_rows, split_meta = split_by_scenario(
        rows, train_ratio=0.60, val_ratio=0.20, random_seed=config.random_seed
    )

    # Audit data split integrity explicitly
    tr_sc = {r["scenario_id"] for r in train_rows}
    va_sc = {r["scenario_id"] for r in val_rows}
    te_sc = {r["scenario_id"] for r in test_rows}
    assert tr_sc.isdisjoint(va_sc) and tr_sc.isdisjoint(te_sc) and va_sc.isdisjoint(te_sc)

    tr_ord = {r["order_id"] for r in train_rows}
    va_ord = {r["order_id"] for r in val_rows}
    te_ord = {r["order_id"] for r in test_rows}
    split_audit = {
        "scenario_overlap_train_val": len(tr_sc & va_sc),
        "scenario_overlap_train_test": len(tr_sc & te_sc),
        "scenario_overlap_val_test": len(va_sc & te_sc),
        "order_overlap_train_val": len(tr_ord & va_ord),
        "order_overlap_train_test": len(tr_ord & te_ord),
        "order_overlap_val_test": len(va_ord & te_ord),
        "finding": (
            "Scenario IDs are strictly disjoint across splits, preventing run/scenario leakage. "
            "Order IDs intentionally repeat across scenarios (V1 simulates 10 scenarios over the same 5 base orders); "
            "data_loader.py's docstring claim of zero order_id overlap was inaccurate and is formally documented here."
        ),
    }

    non_test_rows = train_rows + val_rows
    factories = _model_factory_map(config)

    report: Dict[str, Any] = {
        "phase": "phase10",
        "evaluation_date_utc": eval_ts,
        "dataset_version": config.dataset_version,
        "data_provenance": "synthetic",
        "total_observations": len(rows),
        "split_metadata": split_meta,
        "split_integrity_audit": split_audit,
        "targets": {},
        "selections": {},
        "visualizations": [],
    }

    registry_entries: List[Dict[str, Any]] = []
    viz_paths: List[str] = []

    reg_mae_chart_groups: List[str] = []
    reg_mae_series: Dict[str, List[float]] = {
        "mean_baseline": [],
        "domain_group_baseline": [],
        "linear_regression": [],
        "random_forest": [],
    }
    reg_r2_series: Dict[str, List[float]] = {
        "domain_group_baseline": [],
        "linear_regression": [],
        "random_forest": [],
    }
    cv_chart_groups: List[str] = []
    cv_r2_chart_series: Dict[str, List[float]] = {"linear_regression": [], "random_forest": []}

    for target_name, t_def in TARGET_DEFINITIONS.items():
        task_type = t_def["task_type"]
        folder = TARGET_TO_FOLDER[target_name]
        model_names = list(factories[target_name].keys())

        # 1. Baselines on Train / Val / Test + Non-Test CV
        baseline_evals: Dict[str, Dict[str, Any]] = {}
        if task_type == "regression":
            baseline_defs: Dict[str, Callable[[], Any]] = {
                "mean_baseline": MeanRegressorBaseline,
                "median_baseline": MedianRegressorBaseline,
                "domain_group_baseline": DomainProcessGroupBaseline,
            }
        else:
            baseline_defs = {"majority_baseline": MajorityClassBaseline}

        for b_name, b_cls in baseline_defs.items():
            b_inst = b_cls()
            x_tr_raw, y_tr, _ = select_features_and_target(train_rows, target_name)
            b_inst.fit(x_tr_raw, y_tr)
            b_splits: Dict[str, Any] = {}
            for s_name, s_rows in (("train", train_rows), ("validation", val_rows), ("test", test_rows)):
                sx, sy, _ = select_features_and_target(s_rows, target_name)
                preds = b_inst.predict(sx)
                if task_type == "regression":
                    near_zero = 1.0 if target_name == "energy_kwh" else 0.5
                    b_splits[s_name] = evaluate_regression(sy, preds, near_zero_threshold=near_zero)
                else:
                    probs = [p[1] for p in b_inst.predict_proba(sx)]
                    b_splits[s_name] = evaluate_classification(sy, preds, probs)
            b_cv = run_scenario_group_cv(
                non_test_rows=non_test_rows,
                target_name=target_name,
                model_factory=b_cls,
                task_type=task_type,
                n_splits=n_cv_splits,
                baseline_factory=b_cls,
            )
            b_cv.pop("oof", None)
            baseline_evals[b_name] = {"splits": b_splits, "cv": b_cv}

        # 2. Candidate ML models (loaded Phase 9 artifacts + non-test CV)
        model_evals: Dict[str, Dict[str, Any]] = {}
        loaded_bundles: Dict[str, Dict[str, Any]] = {}
        residual_series_for_plot: Dict[str, List[Dict[str, float]]] = {}

        for m_name in model_names:
            bundle = load_model_artifacts(config.artifacts_dir, folder, m_name)
            loaded_bundles[m_name] = bundle
            meta = bundle["metadata"]
            validate_no_data_leakage(meta["feature_list"], target_name)

            split_eval = _evaluate_loaded_model_splits(
                model=bundle["model"],
                preprocessor=bundle["preprocessor"],
                target_name=target_name,
                task_type=task_type,
                train_rows=train_rows,
                val_rows=val_rows,
                test_rows=test_rows,
            )
            cv_res = run_scenario_group_cv(
                non_test_rows=non_test_rows,
                target_name=target_name,
                model_factory=factories[target_name][m_name],
                task_type=task_type,
                n_splits=n_cv_splits,
            )
            oof_data = cv_res.pop("oof")

            if task_type == "regression":
                gen = analyze_regression_generalization(split_eval["metrics"], cv_res["summary"])
                res_test = analyze_regression_residuals(
                    eval_rows=split_eval["test_rows"],
                    y_true=split_eval["y_test"],
                    y_pred=split_eval["test_preds"],
                    target_name=target_name,
                )
                residual_series_for_plot[m_name] = res_test["raw_points"]
                res_cv_oof = analyze_regression_residuals(
                    eval_rows=oof_data["rows"],
                    y_true=oof_data["actuals"],
                    y_pred=oof_data["preds"],
                    target_name=target_name,
                )
                err_test = analyze_errors_by_category(
                    split_eval["test_rows"], split_eval["y_test"], split_eval["test_preds"], "regression"
                )
                err_oof = analyze_errors_by_category(
                    oof_data["rows"], oof_data["actuals"], oof_data["preds"], "regression"
                )
                model_evals[m_name] = {
                    "splits": split_eval["metrics"],
                    "cv": cv_res,
                    "generalization": gen,
                    "residual_analysis_test": {k: v for k, v in res_test.items() if k != "raw_points"},
                    "residual_analysis_cv_oof": {k: v for k, v in res_cv_oof.items() if k != "raw_points"},
                    "error_analysis_test": err_test,
                    "error_analysis_cv_oof": err_oof,
                }
            else:
                gen = analyze_classification_generalization(split_eval["metrics"], cv_res["summary"])
                err_test = analyze_errors_by_category(
                    split_eval["test_rows"], split_eval["y_test"], split_eval["test_preds"], "classification"
                )
                err_oof = analyze_errors_by_category(
                    oof_data["rows"], oof_data["actuals"], oof_data["preds"], "classification"
                )
                model_evals[m_name] = {
                    "splits": split_eval["metrics"],
                    "cv": cv_res,
                    "generalization": gen,
                    "error_analysis_test": err_test,
                    "error_analysis_cv_oof": err_oof,
                }

        # 3. Comparison & Selection
        if task_type == "regression":
            comparison = build_regression_comparison(target_name, model_evals, baseline_evals)
            selection = select_regression_model(target_name, model_evals, baseline_evals)

            unit = t_def["unit"]
            p1 = save_actual_vs_predicted_svg(
                phase10_reports_dir / f"regression_actual_vs_predicted_{target_name}.svg",
                target_name,
                unit,
                residual_series_for_plot,
            )
            p2 = save_residual_vs_predicted_svg(
                phase10_reports_dir / f"regression_residual_vs_predicted_{target_name}.svg",
                target_name,
                unit,
                residual_series_for_plot,
            )
            p3 = save_residual_distribution_svg(
                phase10_reports_dir / f"regression_residual_distribution_{target_name}.svg",
                target_name,
                unit,
                residual_series_for_plot,
            )
            viz_paths.extend([str(p1), str(p2), str(p3)])

            reg_mae_chart_groups.append(target_name)
            reg_mae_series["mean_baseline"].append(baseline_evals["mean_baseline"]["splits"]["test"]["mae"])
            reg_mae_series["domain_group_baseline"].append(baseline_evals["domain_group_baseline"]["splits"]["test"]["mae"])
            reg_mae_series["linear_regression"].append(model_evals["linear_regression"]["splits"]["test"]["mae"])
            reg_mae_series["random_forest"].append(model_evals["random_forest"]["splits"]["test"]["mae"])

            reg_r2_series["domain_group_baseline"].append(baseline_evals["domain_group_baseline"]["splits"]["test"]["r2"])
            reg_r2_series["linear_regression"].append(model_evals["linear_regression"]["splits"]["test"]["r2"])
            reg_r2_series["random_forest"].append(model_evals["random_forest"]["splits"]["test"]["r2"])

            for f_idx in range(n_cv_splits):
                cv_chart_groups.append(f"{target_name[:4]}-F{f_idx + 1}")
                cv_r2_chart_series["linear_regression"].append(
                    model_evals["linear_regression"]["cv"]["folds"][f_idx]["metrics"]["r2"]
                )
                cv_r2_chart_series["random_forest"].append(
                    model_evals["random_forest"]["cv"]["folds"][f_idx]["metrics"]["r2"]
                )
        else:
            comparison = build_classification_comparison(target_name, model_evals, baseline_evals)
            selection = select_classification_model(target_name, model_evals, baseline_evals)

            cm_data = {m: model_evals[m]["splits"]["test"]["confusion_matrix"] for m in model_names}
            p_cm = save_confusion_matrix_svg(phase10_reports_dir / "classification_confusion_matrix.svg", cm_data)
            curve_data = {
                m: {
                    "roc_curve": model_evals[m]["splits"]["test"]["roc_curve"],
                    "pr_curve": model_evals[m]["splits"]["test"]["pr_curve"],
                    "roc_auc": model_evals[m]["splits"]["test"]["roc_auc"],
                    "pr_auc": model_evals[m]["splits"]["test"]["pr_auc"],
                }
                for m in model_names
            }
            p_roc = save_roc_pr_curves_svg(phase10_reports_dir / "classification_roc_and_pr_curves.svg", curve_data)
            p_bar = save_grouped_bar_chart_svg(
                phase10_reports_dir / "classification_metric_comparison.svg",
                "Quality Classification Test Metrics vs Majority Baseline",
                "Score (0.0 - 1.0)",
                ["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
                {
                    "majority_baseline": [
                        baseline_evals["majority_baseline"]["splits"]["test"]["accuracy"],
                        baseline_evals["majority_baseline"]["splits"]["test"]["precision"],
                        baseline_evals["majority_baseline"]["splits"]["test"]["recall"],
                        baseline_evals["majority_baseline"]["splits"]["test"]["f1_score"],
                        baseline_evals["majority_baseline"]["splits"]["test"]["roc_auc"] or 0.5,
                    ],
                    "logistic_regression": [
                        model_evals["logistic_regression"]["splits"]["test"]["accuracy"],
                        model_evals["logistic_regression"]["splits"]["test"]["precision"],
                        model_evals["logistic_regression"]["splits"]["test"]["recall"],
                        model_evals["logistic_regression"]["splits"]["test"]["f1_score"],
                        model_evals["logistic_regression"]["splits"]["test"]["roc_auc"] or 0.0,
                    ],
                    "random_forest": [
                        model_evals["random_forest"]["splits"]["test"]["accuracy"],
                        model_evals["random_forest"]["splits"]["test"]["precision"],
                        model_evals["random_forest"]["splits"]["test"]["recall"],
                        model_evals["random_forest"]["splits"]["test"]["f1_score"],
                        model_evals["random_forest"]["splits"]["test"]["roc_auc"] or 0.0,
                    ],
                },
                y_max_override=1.05,
            )
            viz_paths.extend([str(p_cm), str(p_roc), str(p_bar)])

        # 4. Save Selected Model Bundle & Register Candidate/Evaluated/Selected/Rejected
        selected_name = selection.get("selected_model")
        if selection["status"] == "selected" and selected_name:
            sel_paths = save_selected_model_bundle(
                selected_root=selected_root,
                target_name=target_name,
                target_folder=folder,
                model_name=selected_name,
                source_artifacts_dir=config.artifacts_dir,
                evaluation_metrics=model_evals[selected_name]["splits"],
                selection_rationale=selection["selection_rationale"],
                evaluation_date_utc=eval_ts,
            )
            selection["saved_artifact_paths"] = {k: str(v) for k, v in sel_paths.items()}
        else:
            st_path = save_no_reliable_model_status(
                selected_root=selected_root,
                target_name=target_name,
                target_folder=folder,
                selection_rationale=selection["selection_rationale"],
                evaluation_date_utc=eval_ts,
            )
            selection["saved_artifact_paths"] = {"selection_status": str(st_path)}

        rejection_reasons = {r["model_name"]: r["reason"] for r in selection.get("rejected_models", [])}
        for m_name in model_names:
            meta = loaded_bundles[m_name]["metadata"]
            is_sel = m_name == selected_name
            registry_entries.append(
                {
                    "model_name": m_name,
                    "prediction_target": target_name,
                    "target_name": folder,
                    "algorithm": type(loaded_bundles[m_name]["model"]).__name__,
                    "model_version": meta["model_version"],
                    "training_dataset": meta["dataset_version"],
                    "feature_list": meta["feature_list"],
                    "evaluation_results": {
                        "splits": model_evals[m_name]["splits"],
                        "cv_summary": model_evals[m_name]["cv"]["summary"],
                    },
                    "lifecycle_status": "selected" if is_sel else "rejected",
                    "evaluated": True,
                    "selected_status": is_sel,
                    "model_artifact_path": str(
                        (selected_root / folder) if is_sel else (config.artifacts_dir / folder / m_name)
                    ),
                    "candidate_artifact_path": str(config.artifacts_dir / folder / m_name),
                    "training_date_utc": meta["training_timestamp_utc"],
                    "evaluation_date_utc": eval_ts,
                    "selection_reason": (
                        selection["selection_rationale"] if is_sel else rejection_reasons.get(m_name, "Not selected.")
                    ),
                }
            )

        report["targets"][target_name] = {
            "baselines": baseline_evals,
            "models": model_evals,
            "comparison": comparison,
        }
        report["selections"][target_name] = selection

    # Cross-target regression comparison & CV fold distribution plots
    p_reg_r2 = save_grouped_bar_chart_svg(
        phase10_reports_dir / "regression_model_comparison_r2.svg",
        "Regression Test R2 Comparison Across Targets",
        "R2 Score",
        reg_mae_chart_groups,
        reg_r2_series,
        y_max_override=1.05,
    )
    p_cv_folds = save_grouped_bar_chart_svg(
        phase10_reports_dir / "cross_validation_fold_distribution.svg",
        "4-Fold Scenario-Grouped CV R2 Distribution Across Regression Targets",
        "Fold R2 Score",
        cv_chart_groups,
        cv_r2_chart_series,
        y_max_override=1.05,
    )
    viz_paths.extend([str(p_reg_r2), str(p_cv_folds)])
    report["visualizations"] = viz_paths

    # Verify PredictionService compatibility with Phase 10 selected models
    selected_service = PredictionService.from_selected(selected_root)
    sample_row = {k: test_rows[0][k] for k in selected_service.time_predictor.expected_features}
    smoke_preds = selected_service.predict_all(sample_row)[0]
    report["selected_prediction_service_verification"] = {
        "loaded_from": str(selected_root),
        "sample_prediction": smoke_preds,
        "quality_predictor_loaded": selected_service.quality_predictor is not None,
    }

    write_model_registry(registry_path, registry_entries)
    report["model_registry_path"] = str(registry_path)

    report_json_path = phase10_reports_dir / "evaluation_report.json"
    report_json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    summary_md_path = phase10_reports_dir / "evaluation_summary.md"
    summary_md_path.write_text(_format_evaluation_summary(report), encoding="utf-8")

    return report


def _format_evaluation_summary(report: Dict[str, Any]) -> str:
    lines = [
        "# AMG-DM Phase 10 Model Evaluation & Selection Summary",
        "",
        f"- **Dataset Version:** `{report['dataset_version']}` (`{report['data_provenance']}`, {report['total_observations']} rows)",
        f"- **Split Strategy:** `{report['split_metadata']['strategy']}`",
        f"- **Train / Val / Test:** {report['split_metadata']['train_rows']} / {report['split_metadata']['val_rows']} / {report['split_metadata']['test_rows']}",
        f"- **Evaluation Date (UTC):** `{report['evaluation_date_utc']}`",
        "",
        "## Selected Models Summary",
        "",
        "| Target | Status | Selected Model | Decision |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for t_name, sel in report["selections"].items():
        lines.append(
            f"| `{t_name}` | `{sel['status']}` | `{sel.get('selected_model')}` | {sel['decision_message']} |"
        )
    lines.append("")
    lines.append("## Regression Test Comparison (vs Domain & Mean Baselines)")
    lines.append("")
    lines.append("| Target | Candidate / Baseline | Test MAE | Test RMSE | Test R2 | Test MedAE | Test MAPE (%) | CV Mean R2 (+/- std) |")
    lines.append("| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for t_name in ("processing_time", "cost", "energy_kwh"):
        for r in report["targets"][t_name]["comparison"]["comparison_rows"]:
            lines.append(
                f"| `{t_name}` | `{r['name']}` | {r['test_mae']} | {r['test_rmse']} | {r['test_r2']} | {r['test_median_ae']} | {r['test_mape_pct']} | {r['cv_r2_mean']} (+/- {r['cv_r2_std']}) |"
            )
    lines.append("")
    lines.append("## Quality Classification Comparison")
    lines.append("")
    lines.append("| Candidate / Baseline | Test Acc | Test Prec | Test Rec | Test F1 | Test ROC-AUC | Test PR-AUC | CM (`tn/fp/fn/tp`) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |")
    for r in report["targets"]["quality_label"]["comparison"]["comparison_rows"]:
        cm = r["test_confusion_matrix"]
        lines.append(
            f"| `{r['name']}` | {r['test_accuracy']} | {r['test_precision']} | {r['test_recall']} | {r['test_f1']} | {r['test_roc_auc']} | {r['test_pr_auc']} | `{cm['tn']}/{cm['fp']}/{cm['fn']}/{cm['tp']}` |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AMG-DM Phase 10 ML Evaluation & Model Selection.")
    parser.add_argument("--version", default="v1")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    cfg = MLConfig(
        dataset_version=args.version,
        processed_dir=Path(f"data/processed/{args.version}"),
        random_seed=args.seed,
    )
    report = run_evaluation_pipeline(cfg)
    print(json.dumps({"selections": report["selections"], "visualizations_count": len(report["visualizations"])}, indent=2))


if __name__ == "__main__":
    main()
