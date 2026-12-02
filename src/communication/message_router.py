"""Central Message Router validating requests, routing to registered modules, & auditing responses."""

from typing import Any, Dict, Optional

from src.communication.communication_logger import CommunicationLogger
from src.communication.config import CommunicationConfig
from src.communication.contract_validator import ContractValidator
from src.communication.error_handler import (
    ERR_ACTION_UNSUPPORTED,
    ERR_CONTRACT_VIOLATION,
    ERR_INTERNAL_EXECUTION,
    ERR_INVALID_REQUEST,
    ERR_MODULE_UNAVAILABLE,
    ERR_TIMEOUT,
    ERR_UNKNOWN_MODULE,
    build_error_response,
    execute_with_timeout,
)
from src.communication.message_models import (
    CommunicationRequest,
    CommunicationResponse,
    ResponseStatus,
)
from src.communication.service_registry import ModuleServiceRegistry


class MessageRouter:
    """Routes standardized requests strictly via registry & contract checks."""

    def __init__(
        self,
        registry: ModuleServiceRegistry,
        validator: ContractValidator,
        logger: CommunicationLogger,
        config: Optional[CommunicationConfig] = None,
    ) -> None:
        self.registry = registry
        self.validator = validator
        self.logger = logger
        self.config = config or CommunicationConfig()

    def route(
        self,
        raw_request: Any,
        timeout_seconds: Optional[float] = None,
    ) -> CommunicationResponse:
        """Validate, execute, verify output contract, and log one inter-module request."""
        ok, errs, req = self.validator.validate_request(raw_request)
        if req is None:
            fallback_req = CommunicationRequest(
                source_module="unknown",
                target_module="unknown",
                action="invalid",
            )
            resp = build_error_response(
                fallback_req,
                ResponseStatus.VALIDATION_ERROR,
                ERR_INVALID_REQUEST,
                "; ".join(errs),
            )
            self.logger.log_exchange(fallback_req, resp)
            return resp

        if not ok:
            resp = build_error_response(
                req,
                ResponseStatus.VALIDATION_ERROR,
                ERR_CONTRACT_VIOLATION,
                "; ".join(errs),
                details={"validation_errors": errs},
            )
            self.logger.log_exchange(req, resp)
            return resp

        if not self.registry.has_module(req.target_module):
            resp = build_error_response(
                req,
                ResponseStatus.ERROR,
                ERR_UNKNOWN_MODULE,
                f"Target module {req.target_module!r} is not registered.",
            )
            self.logger.log_exchange(req, resp)
            return resp

        reg_mod = self.registry.get_module(req.target_module)
        assert reg_mod is not None
        if not reg_mod.descriptor.available:
            resp = build_error_response(
                req,
                ResponseStatus.UNAVAILABLE,
                ERR_MODULE_UNAVAILABLE,
                reg_mod.descriptor.unavailable_reason or f"Module {req.target_module!r} is currently unavailable.",
            )
            self.logger.log_exchange(req, resp)
            return resp

        supported = reg_mod.descriptor.supported_actions
        if supported and req.action not in supported:
            resp = build_error_response(
                req,
                ResponseStatus.VALIDATION_ERROR,
                ERR_ACTION_UNSUPPORTED,
                f"Unsupported action {req.action!r} for module {req.target_module!r}; expected {supported}.",
            )
            self.logger.log_exchange(req, resp)
            return resp

        eff_timeout = timeout_seconds if timeout_seconds is not None else req.metadata.get("timeout_seconds")
        try:
            raw_res = execute_with_timeout(
                reg_mod.handler,
                req.action,
                dict(req.payload),
                timeout_seconds=eff_timeout,
            )
            if not isinstance(raw_res, dict):
                raw_res = {"value": raw_res}
            resp = CommunicationResponse(
                request_id=req.request_id,
                source_module=req.target_module,
                target_module=req.source_module,
                status=ResponseStatus.SUCCESS,
                result=raw_res,
                error=None,
                metadata={"action": req.action},
            )
        except TimeoutError as exc:
            self.logger.log_exception(f"Timeout in {req.target_module}.{req.action}", exc)
            resp = build_error_response(req, ResponseStatus.TIMEOUT, ERR_TIMEOUT, str(exc))
        except Exception as exc:
            self.logger.log_exception(f"Unhandled error in {req.target_module}.{req.action}", exc)
            resp = build_error_response(
                req,
                ResponseStatus.ERROR,
                ERR_INTERNAL_EXECUTION,
                f"{type(exc).__name__}: {exc}",
            )

        out_ok, out_errs = self.validator.validate_response(resp)
        if not out_ok:
            resp = build_error_response(
                req,
                ResponseStatus.ERROR,
                ERR_CONTRACT_VIOLATION,
                f"Response contract violation: {out_errs}",
            )

        self.logger.log_exchange(req, resp)
        return resp
