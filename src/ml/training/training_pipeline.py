"""End-to-end Phase 9 ML training pipeline orchestrator and report generator."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict

from src.ml.config.ml_config import MLConfig, TARGET_DEFINITIONS
from src.ml.explainability.feature_importance import (
    compute_permutation_importance,
    extract_model_native_importance,
)
from src.ml.models.cost_model import build_cost_models
from src.ml.models.energy_model import build_energy_models
from src.ml.models.processing_time_model import build_processing_time_models
from src.ml.models.quality_model import build_quality_models
from src.ml.preprocessing.data_loader import load_enriched_observations, split_by_scenario
from src.ml.training.model_registry import save_model_artifacts
from src.ml.training.train_classification import train_and_evaluate_classifier
from src.ml.training.train_regression import train_and_evaluate_regressor


def run_training_pipeline(config: MLConfig) -> Dict[str, Any]:
    """Train all 8 initial Phase 9 models (4 targets x 2 models), save artifacts & reports."""
    rows = load_enriched_observations(
        processed_dir=config.processed_dir,
        schema_dir=config.schema_dir,
    )
    train_rows, val_rows, test_rows, split_meta = split_by_scenario(
        rows,
        train_ratio=0.60,
        val_ratio=0.20,
        random_seed=config.random_seed,
    )

    builders = {
        "processing_time": build_processing_time_models(config),
        "cost": build_cost_models(config),
        "energy_kwh": build_energy_models(config),
        "quality_label": build_quality_models(config),
    }

    # Map dataset target names to artifact folder names per Phase 9 spec
    target_dirs = {
        "processing_time": "processing_time",
        "cost": "cost",
        "energy_kwh": "energy",
        "quality_label": "quality",
    }

    all_results: Dict[str, Any] = {
        "dataset_version": config.dataset_version,
        "total_observations": len(rows),
        "split_metadata": split_meta,
        "targets": {},
    }

    for target_name, model_dict in builders.items():
        task_type = TARGET_DEFINITIONS[target_name]["task_type"]
        folder_key = target_dirs[target_name]
        all_results["targets"][target_name] = {}

        for model_name, model_obj in model_dict.items():
            if task_type == "regression":
                trained = train_and_evaluate_regressor(
                    model_name=model_name,
                    model=model_obj,
                    target_name=target_name,
                    train_rows=train_rows,
                    val_rows=val_rows,
                    test_rows=test_rows,
                )
            else:
                trained = train_and_evaluate_classifier(
                    model_name=model_name,
                    model=model_obj,
                    target_name=target_name,
                    train_rows=train_rows,
                    val_rows=val_rows,
                    test_rows=test_rows,
                )

            native_imp = extract_model_native_importance(
                model=trained["model"],
                preprocessor=trained["preprocessor"],
                original_features=trained["feature_list"],
            )
            perm_imp = compute_permutation_importance(
                model=trained["model"],
                preprocessor=trained["preprocessor"],
                eval_rows=trained["x_test_raw"],
                y_eval=trained["y_test"],
                feature_names=trained["feature_list"],
                task_type=task_type,
                random_seed=config.random_seed,
            )

            saved_paths = save_model_artifacts(
                target_name=target_name,
                target_folder=folder_key,
                model_name=model_name,
                model=trained["model"],
                preprocessor=trained["preprocessor"],
                feature_list=trained["feature_list"],
                config=config,
                metrics=trained["metrics"],
                split_metadata=split_meta,
                feature_importance=native_imp,
                permutation_importance=perm_imp,
            )

            all_results["targets"][target_name][model_name] = {
                "metrics": trained["metrics"],
                "native_top_5_features": native_imp["ranked_features"][:5],
                "permutation_top_5_features": perm_imp["ranked_features"][:5],
                "artifact_paths": {k: str(v) for k, v in saved_paths.items()},
            }

    config.reports_dir.mkdir(parents=True, exist_ok=True)
    report_json = config.reports_dir / "training_report.json"
    report_json.write_text(json.dumps(all_results, indent=2), encoding="utf-8")

    report_md = config.reports_dir / "training_summary.md"
    report_md.write_text(_build_markdown_report(all_results), encoding="utf-8")

    return all_results


def _build_markdown_report(results: Dict[str, Any]) -> str:
    split = results["split_metadata"]
    lines = [
        f"# AMG-DM Phase 9 ML Baseline Training Report (`{results['dataset_version']}`)",
        "",
        f"- **Total Observations:** `{results['total_observations']}` (synthetic)",
        f"- **Split Strategy:** `{split['strategy']}`",
        f"- **Train:** `{split['train_rows']}` rows (`{len(split['train_scenarios'])}` scenarios, `{split['train_defects']}` defects)",
        f"- **Validation:** `{split['val_rows']}` rows (`{len(split['val_scenarios'])}` scenarios, `{split['val_defects']}` defects)",
        f"- **Test:** `{split['test_rows']}` rows (`{len(split['test_scenarios'])}` scenarios, `{split['test_defects']}` defects)",
        "",
        "## Regression Targets (Test Split)",
        "",
        "| Target | Model | Test MAE | Test RMSE | Test R² |",
        "|---|---|---:|---:|---:|",
    ]
    for target in ("processing_time", "cost", "energy_kwh"):
        for model_name, info in results["targets"][target].items():
            m = info["metrics"]["test"]
            lines.append(f"| `{target}` | `{model_name}` | {m['mae']} | {m['rmse']} | {m['r2']} |")

    lines.extend(
        [
            "",
            "## Classification Target (`quality_label`, Test Split)",
            "",
            "| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Confusion (TN/FP/FN/TP) |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for model_name, info in results["targets"]["quality_label"].items():
        m = info["metrics"]["test"]
        cm = m["confusion_matrix"]
        lines.append(
            f"| `{model_name}` | {m['accuracy']} | {m['precision']} | {m['recall']} | {m['f1_score']} | {m['roc_auc']} | {cm['tn']}/{cm['fp']}/{cm['fn']}/{cm['tp']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train AMG-DM Phase 9 ML Prediction Models.")
    parser.add_argument("--version", default="v1", help="Cleaned dataset version under data/processed/.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    args = parser.parse_args()

    cfg = MLConfig(
        dataset_version=args.version,
        processed_dir=Path("data/processed") / args.version,
        random_seed=args.seed,
    )
    res = run_training_pipeline(cfg)
    print(f"Phase 9 training completed for '{cfg.dataset_version}' (seed={cfg.random_seed}):")
    print((cfg.reports_dir / "training_summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
