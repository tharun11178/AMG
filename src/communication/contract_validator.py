"""Data contract validation reusing repository schemas and Phase 15 input validators."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.communication.config import CommunicationConfig
from src.communication.message_models import (
    CommunicationRequest,
    CommunicationResponse,
    ResponseStatus,
)
from src.dashboard.utils.validation import validate_disruption_form, validate_ml_input_payload


class ContractValidator:
    """Validates inbound module payloads and outbound response envelopes."""

    def __init__(self, config: Optional[CommunicationConfig] = None) -> None:
        self.config = config or CommunicationConfig()
        self._schemas = self._load_existing_schemas()

    def _load_existing_schemas(self) -> Dict[str, Dict[str, Any]]:
        loaded: Dict[str, Dict[str, Any]] = {}
        if self.config.schema_dir.exists():
            for p in sorted(self.config.schema_dir.glob("*.json")):
                try:
                    loaded[p.stem] = json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    continue
        return loaded

    @property
    def loaded_schema_names(self) -> List[str]:
        return sorted(self._schemas.keys())

    def validate_request(self, request: Any) -> Tuple[bool, List[str], Optional[CommunicationRequest]]:
        """Validate envelope structure + target action payload requirements."""
        if isinstance(request, dict):
            try:
                parsed = CommunicationRequest.model_validate(request)
            except Exception as exc:
                return False, [f"Invalid CommunicationRequest envelope: {exc}"], None
        elif isinstance(request, CommunicationRequest):
            parsed = request
        else:
            return False, [f"Unsupported request type {type(request).__name__}."], None

        errors = self._validate_action_payload(parsed.target_module, parsed.action, parsed.payload)
        return len(errors) == 0, errors, parsed

    def _validate_action_payload(self, module: str, action: str, payload: Dict[str, Any]) -> List[str]:
        errors: List[str] = []
        if module == "ml_prediction" and action == "predict":
            features = payload.get("features", payload)
            if not isinstance(features, dict):
                errors.append("ml_prediction.predict requires a dictionary of operation features.")
            else:
                ok, f_errs, _ = validate_ml_input_payload(features)
                if not ok:
                    errors.extend(f_errs)
        elif module == "disruption_detection" and action == "build_disruptions":
            specs = payload.get("specs")
            if specs is not None and not isinstance(specs, list):
                errors.append("specs must be a list of disruption dictionaries.")
            elif isinstance(specs, list):
                for idx, spec in enumerate(specs):
                    if not isinstance(spec, dict) or "event_type" not in spec:
                        errors.append(f"specs[{idx}] must be a dict containing 'event_type'.")
                    elif "start_time" not in spec or "duration" not in spec:
                        errors.append(f"specs[{idx}] requires numeric 'start_time' and 'duration'.")
        elif module == "intelligent_rescheduling" and action == "compare":
            if "events" in payload and not isinstance(payload["events"], list):
                errors.append("'events' must be a list when supplied.")
            if "schedule_source" in payload and payload["schedule_source"] not in ("phase11_ga", "phase12_pareto", "phase7_fcfs"):
                errors.append(f"Invalid schedule_source {payload['schedule_source']!r}.")
        elif module == "manufacturing_genome" and action == "inspect_node":
            if not str(payload.get("node_id", "")).strip():
                errors.append("manufacturing_genome.inspect_node requires non-empty 'node_id'.")
        elif module == "reporting" and action == "export":
            if not str(payload.get("report_key", "")).strip():
                errors.append("reporting.export requires non-empty 'report_key'.")
            fmt = str(payload.get("fmt", "csv")).lower()
            if fmt not in ("csv", "md", "html", "pdf"):
                errors.append(f"Unsupported export format {fmt!r}.")
        return errors

    def validate_response(self, response: Any) -> Tuple[bool, List[str]]:
        """Verify outbound response conforms to CommunicationResponse schema & error invariants."""
        if not isinstance(response, CommunicationResponse):
            return False, ["Response is not a CommunicationResponse instance."]
        errors: List[str] = []
        if response.status == ResponseStatus.SUCCESS and response.error is not None:
            errors.append("SUCCESS response must not include an error object.")
        if response.status in (ResponseStatus.ERROR, ResponseStatus.UNAVAILABLE, ResponseStatus.VALIDATION_ERROR, ResponseStatus.TIMEOUT) and response.error is None:
            errors.append(f"{response.status.value} response must attach structured CommunicationError.")
        return len(errors) == 0, errors
