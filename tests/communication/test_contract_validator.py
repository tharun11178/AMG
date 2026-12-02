"""Unit tests for ContractValidator."""

from src.communication.contract_validator import ContractValidator
from src.communication.message_models import (
    CommunicationRequest,
    CommunicationResponse,
    ResponseStatus,
)


def test_request_and_action_payload_validation():
    cv = ContractValidator()
    assert "machines_schema" in cv.loaded_schema_names

    ok, errs, parsed = cv.validate_request(
        {
            "source_module": "dashboard",
            "target_module": "manufacturing_genome",
            "action": "inspect_node",
            "payload": {"node_id": ""},
        }
    )
    assert ok is False
    assert parsed is not None
    assert "node_id" in errs[0]

    ok2, errs2, _ = cv.validate_request(
        {
            "source_module": "dashboard",
            "target_module": "ml_prediction",
            "action": "predict",
            "payload": {"features": {"quantity": -10}},
        }
    )
    assert ok2 is False
    assert len(errs2) >= 1


def test_response_contract_invariants():
    cv = ContractValidator()
    bad_resp = CommunicationResponse(
        request_id="REQ-1",
        source_module="a",
        target_module="b",
        status=ResponseStatus.ERROR,
        error=None,
    )
    ok, _ = cv.validate_response(bad_resp)
    assert ok is False
