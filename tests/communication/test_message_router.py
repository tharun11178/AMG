"""Unit tests for MessageRouter using mock registered modules."""

import time

from src.communication.communication_logger import CommunicationLogger
from src.communication.config import CommunicationConfig
from src.communication.contract_validator import ContractValidator
from src.communication.error_handler import (
    ERR_ACTION_UNSUPPORTED,
    ERR_INTERNAL_EXECUTION,
    ERR_MODULE_UNAVAILABLE,
    ERR_TIMEOUT,
    ERR_UNKNOWN_MODULE,
)
from src.communication.message_models import CommunicationRequest, ResponseStatus
from src.communication.message_router import MessageRouter
from src.communication.service_registry import ModuleServiceRegistry


def _build_mock_router(tmp_path):
    cfg = CommunicationConfig(sqlite_log_path=tmp_path / "comm.db")
    logger = CommunicationLogger(cfg)
    reg = ModuleServiceRegistry()

    def _mock_handler(action, payload):
        if action == "ok":
            return {"echo": payload.get("msg", "hello")}
        if action == "explode":
            raise RuntimeError("boom")
        if action == "hang":
            time.sleep(0.2)
            return {}
        return {}

    reg.register_module("alpha", "Mock module", "Test", _mock_handler, supported_actions=["ok", "explode", "hang"])
    return MessageRouter(reg, ContractValidator(cfg), logger, cfg), reg, logger


def test_router_happy_and_failure_paths(tmp_path):
    router, reg, logger = _build_mock_router(tmp_path)

    r_ok = router.route(CommunicationRequest(source_module="ui", target_module="alpha", action="ok", payload={"msg": "hi"}))
    assert r_ok.status == ResponseStatus.SUCCESS
    assert r_ok.result["echo"] == "hi"

    r_unknown = router.route(CommunicationRequest(source_module="ui", target_module="ghost", action="ok"))
    assert r_unknown.status == ResponseStatus.ERROR
    assert r_unknown.error.code == ERR_UNKNOWN_MODULE

    r_bad_act = router.route(CommunicationRequest(source_module="ui", target_module="alpha", action="bad"))
    assert r_bad_act.status == ResponseStatus.VALIDATION_ERROR
    assert r_bad_act.error.code == ERR_ACTION_UNSUPPORTED

    r_exc = router.route(CommunicationRequest(source_module="ui", target_module="alpha", action="explode"))
    assert r_exc.status == ResponseStatus.ERROR
    assert r_exc.error.code == ERR_INTERNAL_EXECUTION

    r_to = router.route(CommunicationRequest(source_module="ui", target_module="alpha", action="hang"), timeout_seconds=0.03)
    assert r_to.status == ResponseStatus.TIMEOUT
    assert r_to.error.code == ERR_TIMEOUT

    reg.set_availability("alpha", False, "Offline drill")
    r_unavail = router.route(CommunicationRequest(source_module="ui", target_module="alpha", action="ok"))
    assert r_unavail.status == ResponseStatus.UNAVAILABLE
    assert r_unavail.error.code == ERR_MODULE_UNAVAILABLE

    logs = logger.get_recent_request_logs(limit=20)
    assert len(logs) == 6
