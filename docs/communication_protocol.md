# Communication Protocol & Data Contracts

## 1. Standardized Request Envelope (`CommunicationRequest`)
```json
{
  "request_id": "REQ-A1B2C3D4E5F6",
  "source_module": "dashboard",
  "target_module": "manufacturing_genome",
  "action": "inspect_node",
  "timestamp": "2026-12-02T14:20:00Z",
  "payload": {"node_id": "OPERATION:O005-01"},
  "metadata": {}
}
```

## 2. Standardized Response Envelope (`CommunicationResponse`)
```json
{
  "request_id": "REQ-A1B2C3D4E5F6",
  "source_module": "manufacturing_genome",
  "target_module": "dashboard",
  "status": "SUCCESS",
  "timestamp": "2026-12-02T14:20:00Z",
  "result": {"ok": true, "node_id": "OPERATION:O005-01"},
  "error": null,
  "metadata": {"action": "inspect_node"}
}
```

## 3. Canonical Status & Error Codes
- `SUCCESS` / `FALLBACK`: Operation completed cleanly (or via Phase 7 fallback estimator when `ml_prediction` is unavailable).
- `VALIDATION_ERROR`: `ERR_INVALID_REQUEST`, `ERR_CONTRACT_VIOLATION`, `ERR_ACTION_UNSUPPORTED` (HTTP `422`).
- `UNAVAILABLE`: `ERR_MODULE_UNAVAILABLE` (HTTP `503`).
- `TIMEOUT`: `ERR_TIMEOUT` (HTTP `504`).
- `ERROR`: `ERR_UNKNOWN_MODULE` (HTTP `404`), `ERR_INTERNAL_EXECUTION` (HTTP `500`).

## 4. Schema Reuse (`ContractValidator`)
Reuses all JSON schemas under `data/schemas/*.json` alongside existing strict validation functions (`validate_ml_input_payload`, `validate_disruption_form`).
