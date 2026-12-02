"""Unit tests for ErrorHandler and timeout protection."""

import time
import pytest

from src.communication.error_handler import ERR_TIMEOUT, build_error_response, execute_with_timeout
from src.communication.message_models import CommunicationRequest, ResponseStatus


def test_error_response_and_timeout():
    req = CommunicationRequest(source_module="ui", target_module="slow_mod", action="work")
    err = build_error_response(req, ResponseStatus.TIMEOUT, ERR_TIMEOUT, "Timed out")
    assert err.error.code == ERR_TIMEOUT
    assert err.source_module == "slow_mod"

    def _slow():
        time.sleep(0.25)
        return {"ok": True}

    with pytest.raises(TimeoutError):
        execute_with_timeout(_slow, timeout_seconds=0.03)
