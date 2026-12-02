"""Phase 9/10 Machine Learning prediction, evaluation inspection, and feature-importance service."""

from pathlib import Path
from typing import Any, Dict, List

from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.utils.caching import cached_resource
from src.dashboard.utils.data_loader import load_json_document
from src.dashboard.utils.validation import validate_ml_input_payload
from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.ml.prediction.prediction_service import PredictionService


@cached_resource(maxsize=4)
def _load_selected_ml_service_cached(selected_dir_str: str) -> PredictionService:
    return PredictionService.from_selected(Path(selected_dir_str))


def get_ml_metadata_and_defaults(config: DashboardConfig = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Load selected model status, registry, Phase 10 evaluation report, feature importances & default inputs."""
    registry_res = load_json_document(config.ml_models_dir / "model_registry.json")
    eval_res = load_json_document(config.ml_reports_dir / "phase10" / "evaluation_report.json")
    qual_sel_res = load_json_document(config.ml_selected_dir / "quality" / "selection_status.json")

    selected_statuses: Dict[str, Any] = {}
    importances: Dict[str, List[Dict[str, Any]]] = {}
    for target in ("processing_time", "cost", "energy", "quality"):
        st = load_json_document(config.ml_selected_dir / target / "selection_status.json")
        selected_statuses[target] = st["data"] if st["ok"] else {"status": "unavailable", "message": st["error"]}
        fi_path = config.ml_models_dir / target / "linear_regression" / "feature_importance.json"
        if not fi_path.exists():
            fi_path = config.ml_models_dir / target / "logistic_regression" / "feature_importance.json"
        if fi_path.exists():
            fi = load_json_document(fi_path)
            if fi["ok"] and isinstance(fi["data"], dict):
                native = fi["data"].get("native_importance", {})
                importances[target] = list(native.get("ranked_features", []))

    # Build valid operation preset from cleaned V1 entities
    presets: List[Dict[str, Any]] = []
    try:
        ds = load_cleaned_datasets(config.processed_v1_dir, config.schema_dir)
        orders = {str(r["order_id"]): r for r in ds["orders"]}
        products = {str(r["product_id"]): r for r in ds["products"]}
        materials = {str(r["material_id"]): r for r in ds["materials"]}
        processes = {str(r["process_id"]): r for r in ds["processes"]}
        machines = {str(r["machine_id"]): r for r in ds["machines"]}
        tools = {str(r["tool_id"]): r for r in ds["tools"]}
        compat = {(str(r["operation_id"]), str(r["machine_id"])): r for r in ds["operation_machine_compatibility"]}
        for op in ds["operations"][:10]:
            oid = str(op["operation_id"])
            ord_row = orders[str(op["order_id"])]
            prod = products[str(ord_row["product_id"])]
            mat = materials[str(prod["material_id"])]
            proc = processes[str(op["process_id"])]
            tool = tools.get(str(op.get("required_tool_id", "")))
            # Pick first compatible machine for realistic preset
            comp_m = next((c for c in ds["operation_machine_compatibility"] if str(c["operation_id"]) == oid and c.get("compatible")), None)
            m_row = machines[str(comp_m["machine_id"])] if comp_m else ds["machines"][0]
            presets.append(
                {
                    "preset_label": f"{oid} on {m_row['machine_id']} ({proc['process_name']})",
                    "quantity": int(op["quantity"]),
                    "operation_complexity": int(op["operation_complexity"]),
                    "setup_time": float(op["setup_time"]),
                    "batch_size": int(op["batch_size"]),
                    "machine_speed_factor": float(m_row["speed_factor"]),
                    "machine_hourly_cost": float(m_row["hourly_cost"]),
                    "machine_power_kw": float(m_row["power_kw"]),
                    "machine_workload": 0.45,
                    "machine_reliability": float(m_row["reliability"]),
                    "machine_availability": float(m_row["availability"]),
                    "machine_age": int(m_row["machine_age"]),
                    "product_complexity": int(prod["complexity"]),
                    "product_weight_kg": float(prod["weight_kg"]),
                    "material_hardness": float(mat["hardness"]),
                    "material_density": float(mat["density"]),
                    "tool_condition": float(tool["condition_score"]) if tool else 0.85,
                    "tool_remaining_life": float(tool["remaining_life"]) if tool else 100.0,
                    "compatibility_score": float(comp_m.get("compatibility_score", 0.85)) if comp_m else 0.85,
                    "capability_level": int(comp_m.get("capability_level", 2)) if comp_m else 2,
                    "process_id": str(op["process_id"]),
                    "process_category": str(proc["process_category"]),
                    "machine_type": str(m_row["machine_type"]),
                    "material_type": str(mat["material_type"]),
                    "shift": "SHIFT_1",
                }
            )
    except Exception:
        presets = []

    return {
        "ok": True,
        "registry": registry_res["data"] if registry_res["ok"] else None,
        "evaluation_report": eval_res["data"] if eval_res["ok"] else None,
        "quality_selection_status": qual_sel_res["data"] if qual_sel_res["ok"] else None,
        "selected_statuses": selected_statuses,
        "feature_importances": importances,
        "presets": presets,
    }


def predict_operation_outcomes(
    form_payload: Dict[str, Any],
    config: DashboardConfig = DEFAULT_CONFIG,
) -> Dict[str, Any]:
    """Validate manual features cleanly and run Phase 10 selected ML predictors (no retraining)."""
    is_valid, errors, cleaned = validate_ml_input_payload(form_payload)
    if not is_valid:
        return {"ok": False, "errors": errors, "predictions": None}

    try:
        svc = _load_selected_ml_service_cached(str(config.ml_selected_dir))
        result = svc.predict_all(cleaned)[0]
    except Exception as exc:
        return {
            "ok": False,
            "errors": [f"Model artifact loading or inference error: {exc}"],
            "predictions": None,
        }

    return {
        "ok": True,
        "errors": [],
        "validated_features": cleaned,
        "predictions": result,
        "quality_unavailable_reason": svc.quality_unavailable_reason,
    }
