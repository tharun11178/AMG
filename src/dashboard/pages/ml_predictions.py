"""Page 03: Phase 10 Selected Machine Learning Predictions."""

import html
from typing import Any, Dict, Optional

from src.dashboard.components.metric_cards import render_metric_cards
from src.dashboard.components.notifications import render_alert, render_empty_state
from src.dashboard.components.tables import render_table
from src.dashboard.config import DEFAULT_CONFIG, DashboardConfig
from src.dashboard.services.ml_service import (
    get_ml_metadata_and_defaults,
    predict_operation_outcomes,
)
from src.dashboard.utils.formatting import fmt_num, provenance_badge


def render_ml_predictions_page(
    submitted_form: Optional[Dict[str, Any]] = None,
    preset_idx: int = 0,
    config: DashboardConfig = DEFAULT_CONFIG,
) -> str:
    meta = get_ml_metadata_and_defaults(config)
    presets = meta["presets"]
    if submitted_form:
        active_vals = dict(submitted_form)
    elif presets:
        idx = max(0, min(preset_idx, len(presets) - 1))
        active_vals = dict(presets[idx])
    else:
        active_vals = {
            "quantity": 10, "operation_complexity": 3, "setup_time": 12.0, "batch_size": 5,
            "machine_speed_factor": 1.0, "machine_hourly_cost": 450.0, "machine_power_kw": 12.0,
            "machine_workload": 0.45, "machine_reliability": 0.96, "machine_availability": 0.95,
            "machine_age": 4, "product_complexity": 3, "product_weight_kg": 4.2,
            "material_hardness": 210.0, "material_density": 7.85, "tool_condition": 0.9,
            "tool_remaining_life": 120.0, "compatibility_score": 0.9, "capability_level": 2,
            "process_id": "P01", "process_category": "TURNING", "machine_type": "CNC_LATHE",
            "material_type": "STEEL", "shift": "SHIFT_1",
        }

    pred_out: Optional[Dict[str, Any]] = None
    err_banner = ""
    if submitted_form is not None:
        pred_out = predict_operation_outcomes(active_vals, config=config)
        if not pred_out["ok"]:
            err_banner = render_alert("error", "Input Validation / Inference Error", " | ".join(pred_out["errors"]))
    elif presets:
        # Initial page load uses the validated first V1 operation preset via inference only (zero retraining)
        pred_out = predict_operation_outcomes(active_vals, config=config)

    # Render quality notice honestly per Phase 10 status
    q_stat = meta.get("quality_selection_status") or {}
    q_notice = render_alert(
        "warning",
        "Quality Classification Model Notice (Phase 10 Audit)",
        q_stat.get("message", "No reliable quality classifier selected.") + " " + q_stat.get("selection_rationale", ""),
    )

    pred_cards = ""
    if pred_out and pred_out["ok"] and pred_out["predictions"]:
        pr = pred_out["predictions"]
        pred_cards = render_metric_cards(
            [
                {"label": "Predicted Processing Time", "value": fmt_num(pr.get("predicted_processing_time_min"), 2, "min"), "sub": f"Model: {pr.get('time_model_name')} ({pr.get('time_model_version', '0.1.0-phase9')})", "tone": "info", "tag": "Predicted"},
                {"label": "Predicted Cost", "value": fmt_num(pr.get("predicted_cost_inr"), 2, "INR"), "sub": f"Model: {pr.get('cost_model_name')}", "tone": "info", "tag": "Predicted"},
                {"label": "Predicted Energy", "value": fmt_num(pr.get("predicted_energy_kwh"), 3, "kWh"), "sub": f"Model: {pr.get('energy_model_name')}", "tone": "info", "tag": "Predicted"},
                {"label": "Predicted Quality Risk", "value": "UNAVAILABLE (Not Selected)" if pr.get("predicted_quality_label") is None else str(pr.get("predicted_quality_label")), "sub": "Prob: Unavailable (Phase 10 V1 imbalance policy)", "tone": "warning", "tag": "Honest Status"},
            ]
        )

    # Selected models summary table
    reg_models = (meta.get("registry") or {}).get("models", [])
    sel_rows = []
    for tgt, st in meta["selected_statuses"].items():
        sel_rows.append(
            {
                "target": tgt,
                "status": st.get("status", "unknown"),
                "selected_model": st.get("selected_model") or "NONE (Rejected)",
                "notes": st.get("message", st.get("selection_rationale", ""))[:140],
            }
        )

    preset_opts = "".join(
        f'<option value="{i}" {"selected" if i == preset_idx else ""}>{html.escape(p["preset_label"])}</option>'
        for i, p in enumerate(presets)
    )

    num_fields = [
        ("quantity", "Quantity (units)", "1", "10000", "1"),
        ("operation_complexity", "Op Complexity (1-10)", "1", "10", "1"),
        ("setup_time", "Setup Time (min)", "0", "240", "0.1"),
        ("batch_size", "Batch Size", "1", "10000", "1"),
        ("machine_speed_factor", "Speed Factor", "0.2", "5", "0.05"),
        ("machine_hourly_cost", "Hourly Cost (INR)", "10", "100000", "1"),
        ("machine_power_kw", "Machine Power (kW)", "0.5", "500", "0.1"),
        ("machine_workload", "Workload (0-1)", "0", "1", "0.05"),
        ("machine_reliability", "Reliability (0-1)", "0.01", "1", "0.01"),
        ("machine_availability", "Availability (0-1)", "0.01", "1", "0.01"),
        ("machine_age", "Machine Age (yrs)", "0", "60", "1"),
        ("product_complexity", "Product Complexity", "1", "10", "1"),
        ("product_weight_kg", "Product Weight (kg)", "0.01", "10000", "0.1"),
        ("material_hardness", "Material Hardness", "1", "1000", "1"),
        ("material_density", "Material Density", "0.1", "30", "0.05"),
        ("tool_condition", "Tool Condition (0-1)", "0.01", "1", "0.01"),
        ("tool_remaining_life", "Tool Rem. Life (m)", "0", "10000", "1"),
        ("compatibility_score", "Compat Score (0-1)", "0.01", "1", "0.01"),
        ("capability_level", "Capability Lvl (1-5)", "1", "5", "1"),
    ]
    cat_fields = [
        ("process_id", "Process ID"),
        ("process_category", "Process Category"),
        ("machine_type", "Machine Type"),
        ("material_type", "Material Type"),
        ("shift", "Shift"),
    ]
    inputs_html = []
    for k, lbl, lo, hi, step in num_fields:
        inputs_html.append(
            f'<label class="filter-field"><span>{html.escape(lbl)}</span>'
            f'<input type="number" name="{k}" min="{lo}" max="{hi}" step="{step}" value="{html.escape(str(active_vals.get(k, "")))}" required/></label>'
        )
    for k, lbl in cat_fields:
        inputs_html.append(
            f'<label class="filter-field"><span>{html.escape(lbl)}</span>'
            f'<input type="text" name="{k}" value="{html.escape(str(active_vals.get(k, "")))}" required/></label>'
        )

    return f"""
{q_notice}
{err_banner}
{pred_cards}
<div class="card">
  <h2>Load Verified Operation Preset or Customize Inputs {provenance_badge("predicted")}</h2>
  <form class="filter-bar" method="get" action="/ml">
    <label class="filter-field"><span>V1 Operation Preset</span><select name="preset">{preset_opts}</select></label>
    <button class="btn-secondary" type="submit">Load Preset</button>
  </form>
  <form method="post" action="/ml/predict">
    <div class="grid-3">{''.join(inputs_html)}</div>
    <div style="margin-top:14px;">
      <button class="btn-primary" type="submit">Run Saved Phase 10 Prediction Pipeline (No Retraining)</button>
    </div>
  </form>
</div>
<div class="card">
  <h2>Selected Model Governance &amp; Limitations {provenance_badge("experiment")}</h2>
  {render_table(sel_rows, [("target", "Target"), ("status", "Selection Status"), ("selected_model", "Selected Model"), ("notes", "Phase 10 Rationale")])}
  <p class="table-note"><strong>Prediction Limitations:</strong> Trained on 150 synthetic observations (90 train / 30 val / 30 test) assuming stationary linear relationships under standard shift noise. Do not extrapolate beyond V1 bounds.</p>
</div>
"""
