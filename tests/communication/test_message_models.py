"""Unit tests for Pydantic message and event models."""

import pytest
from pydantic import ValidationError

from src.communication.event_models import CommunicationEvent
from src.communication.message_models import (
    CommunicationError,
    CommunicationRequest,
    CommunicationResponse,
    ResponseStatus,
)


def test_request_and_response_models():
    req = CommunicationRequest(
        source_module="dashboard",
        target_module="ml_prediction",
        action="predict",
        payload={"x": 1},
    )
    assert req.request_id.startswith("REQ-")
    assert req.source_module == "dashboard"

    with pytest.raises(ValidationError):
        CommunicationRequest(source_module="   ", target_module="ml_prediction", action="predict")

    resp = CommunicationResponse(
        request_id=req.request_id,
        source_module="ml_prediction",
        target_module="dashboard",
        status=ResponseStatus.SUCCESS,
        result={"ok": True},
    )
    assert resp.status == ResponseStatus.SUCCESS


def test_event_model_validation():
    evt = CommunicationEvent(event_type="graph_created", source_module="manufacturing_genome")
    assert evt.event_type == "GRAPH_CREATED"
    assert evt.event_id.startswith("EVT-")

    with pytest.raises(ValidationError):
        CommunicationEvent(event_type="INVALID_EVENT_NAME", source_module="test")
