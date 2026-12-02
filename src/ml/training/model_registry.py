"""Model artifact serialization and metadata registry under artifacts/ml_models/."""

from datetime import datetime, timezone
import json
from pathlib import Path
import pickle
from typing import Any, Dict, List, Sequence

from src.ml.config.ml_config import MLConfig, TARGET_DEFINITIONS
from src.ml.preprocessing.preprocessing_pipeline import PreprocessingPipeline


def save_model_artifacts(
    target_name: str,
    target_folder: str,
    model_name: str,
    model: object,
    preprocessor: PreprocessingPipeline,
    feature_list: Sequence[str],
    config: MLConfig,
    metrics: Dict[str, Any],
    split_metadata: Dict[str, Any],
    feature_importance: Dict[str, Any],
    permutation_importance: Dict[str, Any],
) -> Dict[str, Path]:
    """Save trained model, fitted preprocessing pipeline, metadata, and importance JSONs."""
    model_dir = config.artifacts_dir / target_folder / model_name
    model_dir.mkdir(parents=True, exist_ok=True)

    model_path = model_dir / "model.pkl"
    with model_path.open("wb") as handle:
        pickle.dump(model, handle)

    prep_path = model_dir / "preprocessor.pkl"
    with prep_path.open("wb") as handle:
        pickle.dump(preprocessor, handle)

    metadata = {
        "model_name": model_name,
        "model_version": "0.1.0-phase9",
        "target_name": target_name,
        "target_definition": TARGET_DEFINITIONS[target_name],
        "feature_list": list(feature_list),
        "transformed_feature_count": len(preprocessor.get_transformed_feature_names()),
        "dataset_version": config.dataset_version,
        "data_provenance": "synthetic",
        "random_seed": config.random_seed,
        "training_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "training_configuration": config.to_dict(),
        "split_metadata": split_metadata,
        "metrics": metrics,
    }
    meta_path = model_dir / "metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    imp_path = model_dir / "feature_importance.json"
    imp_path.write_text(
        json.dumps(
            {
                "native_importance": feature_importance,
                "permutation_importance": permutation_importance,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return {
        "model": model_path,
        "preprocessor": prep_path,
        "metadata": meta_path,
        "feature_importance": imp_path,
    }


def load_model_artifacts(
    artifacts_dir: Path,
    target_name: str,
    model_name: str,
) -> Dict[str, Any]:
    """Reload saved model, fitted preprocessor, and metadata from artifacts/ml_models/."""
    model_dir = artifacts_dir / target_name / model_name
    if not model_dir.exists():
        raise FileNotFoundError(f"Saved model directory not found: {model_dir}")

    with (model_dir / "model.pkl").open("rb") as handle:
        model = pickle.load(handle)
    with (model_dir / "preprocessor.pkl").open("rb") as handle:
        preprocessor = pickle.load(handle)
    metadata = json.loads((model_dir / "metadata.json").read_text(encoding="utf-8"))

    return {
        "model": model,
        "preprocessor": preprocessor,
        "metadata": metadata,
    }


def save_selected_model_bundle(
    selected_root: Path,
    target_name: str,
    target_folder: str,
    model_name: str,
    source_artifacts_dir: Path,
    evaluation_metrics: Dict[str, Any],
    selection_rationale: str,
    evaluation_date_utc: str,
) -> Dict[str, Path]:
    """Save approved Phase 10 selected model bundle without mutating Phase 9 model folders."""
    source_bundle = load_model_artifacts(source_artifacts_dir, target_folder, model_name)
    src_meta = source_bundle["metadata"]

    target_dir = selected_root / target_folder
    target_dir.mkdir(parents=True, exist_ok=True)

    model_path = target_dir / "model.pkl"
    with model_path.open("wb") as handle:
        pickle.dump(source_bundle["model"], handle)

    prep_path = target_dir / "preprocessor.pkl"
    with prep_path.open("wb") as handle:
        pickle.dump(source_bundle["preprocessor"], handle)

    selected_metadata = {
        **src_meta,
        "selected_status": "selected",
        "selection_phase": "phase10",
        "evaluation_date_utc": evaluation_date_utc,
        "selection_rationale": selection_rationale,
        "evaluation_metrics": evaluation_metrics,
        "source_artifact_dir": str(source_artifacts_dir / target_folder / model_name),
    }
    meta_path = target_dir / "metadata.json"
    meta_path.write_text(json.dumps(selected_metadata, indent=2), encoding="utf-8")

    status_path = target_dir / "selection_status.json"
    status_path.write_text(
        json.dumps(
            {
                "target_name": target_name,
                "status": "selected",
                "selected_model": model_name,
                "evaluation_date_utc": evaluation_date_utc,
                "selection_rationale": selection_rationale,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return {
        "model": model_path,
        "preprocessor": prep_path,
        "metadata": meta_path,
        "selection_status": status_path,
    }


def save_no_reliable_model_status(
    selected_root: Path,
    target_name: str,
    target_folder: str,
    selection_rationale: str,
    evaluation_date_utc: str,
) -> Path:
    """Record explicit non-selection status when no candidate model meets reliability gates."""
    target_dir = selected_root / target_folder
    target_dir.mkdir(parents=True, exist_ok=True)
    for stale in ("model.pkl", "preprocessor.pkl", "metadata.json"):
        stale_path = target_dir / stale
        if stale_path.exists():
            stale_path.unlink()

    status_path = target_dir / "selection_status.json"
    status_path.write_text(
        json.dumps(
            {
                "target_name": target_name,
                "status": "no_reliable_model_selected",
                "selected_model": None,
                "message": "No reliable model selected for this prediction task.",
                "evaluation_date_utc": evaluation_date_utc,
                "selection_rationale": selection_rationale,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return status_path


def load_selected_model_bundle(selected_root: Path, target_folder: str) -> Dict[str, Any]:
    """Load Phase 10 selected model bundle from artifacts/ml_models/selected/<target_folder>/."""
    target_dir = selected_root / target_folder
    status_path = target_dir / "selection_status.json"
    if not status_path.exists():
        raise FileNotFoundError(f"Selected model status file not found: {status_path}")

    status_payload = json.loads(status_path.read_text(encoding="utf-8"))
    if status_payload.get("status") != "selected":
        raise RuntimeError(status_payload.get("message", f"No reliable model selected for '{target_folder}'."))

    with (target_dir / "model.pkl").open("rb") as handle:
        model = pickle.load(handle)
    with (target_dir / "preprocessor.pkl").open("rb") as handle:
        preprocessor = pickle.load(handle)
    metadata = json.loads((target_dir / "metadata.json").read_text(encoding="utf-8"))

    return {
        "model": model,
        "preprocessor": preprocessor,
        "metadata": metadata,
        "selection_status": status_payload,
    }


def write_model_registry(registry_path: Path, entries: List[Dict[str, Any]]) -> Path:
    """Write consolidated candidate/evaluated/selected/rejected model registry JSON."""
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "registry_version": "1.0.0-phase10",
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_models": len(entries),
        "selected_summary": {
            e["target_name"]: e["model_name"]
            for e in entries
            if e.get("lifecycle_status") == "selected"
        },
        "models": entries,
    }
    registry_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return registry_path
