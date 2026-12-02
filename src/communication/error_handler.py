"""Standard error taxonomy, timeout execution wrapper, and structured error response builders."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Any, Callable, Dict, Optional

from src.communication.message_models import (
    CommunicationError,
    CommunicationRequest,
    CommunicationResponse,
    ResponseStatus,
)

ERR_UNKNOWN_MODULE = "ERR_UNKNOWN_MODULE"
ERR_MODULE_UNAVAILABLE = "ERR_MODULE_UNAVAILABLE"
ERR_INVALID_REQUEST = "ERR_INVALID_REQUEST"
ERR_CONTRACT_VIOLATION = "ERR_CONTRACT_VIOLATION"
ERR_ACTION_UNSUPPORTED = "ERR_ACTION_UNSUPPORTED"
ERR_TIMEOUT = "ERR_TIMEOUT"
ERR_INTERNAL_EXECUTION = "ERR_INTERNAL_EXECUTION"


def build_error_response(
    request: CommunicationRequest,
    status: ResponseStatus,
    code: str,
    message: str,
    details: Optional[Dict[str, Any]] = None,
) -> CommunicationResponse:
    """Create a uniform, non-silent error envelope echoing source and target context."""
    return CommunicationResponse(
        request_id=request.request_id,
        source_module=request.target_module,
        target_module=request.source_module,
        status=status,
        result={},
        error=CommunicationError(code=code, message=message, details=details),
    )


def execute_with_timeout(
    fn: Callable[..., Dict[str, Any]],
    *args: Any,
    timeout_seconds: Optional[float] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Run handler synchronously or under bounded worker timeout without hanging API callers."""
    if timeout_seconds is None or timeout_seconds <= 0:
        return fn(*args, **kwargs)
    with ThreadPoolExecutor(max_workers=1) as pool:
        fut = pool.submit(fn, *args, **kwargs)
        try:
            return fut.result(timeout=timeout_seconds)
        except FuturesTimeoutError as exc:
            raise TimeoutError(f"Module execution exceeded {timeout_seconds:.2f}s timeout.") from exc
