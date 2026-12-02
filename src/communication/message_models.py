"""Pydantic v2 request, response, error, and module descriptor contracts."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field, field_validator


class ResponseStatus(str, Enum):
    SUCCESS = "SUCCESS"
    FALLBACK = "FALLBACK"
    ERROR = "ERROR"
    UNAVAILABLE = "UNAVAILABLE"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    TIMEOUT = "TIMEOUT"


class CommunicationError(BaseModel):
    """Structured non-silent error descriptor carried on failed responses."""

    code: str
    message: str
    details: Optional[Dict[str, Any]] = None


class CommunicationRequest(BaseModel):
    """Canonical inbound/inter-module request envelope."""

    request_id: str = Field(default_factory=lambda: f"REQ-{uuid.uuid4().hex[:12].upper()}")
    source_module: str = Field(..., min_length=1)
    target_module: str = Field(..., min_length=1)
    action: str = Field(..., min_length=1)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    payload: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("source_module", "target_module", "action")
    @classmethod
    def _strip_non_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be whitespace only.")
        return cleaned


class CommunicationResponse(BaseModel):
    """Canonical outbound response envelope returned by MessageRouter."""

    request_id: str
    source_module: str
    target_module: str
    status: ResponseStatus
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    result: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[CommunicationError] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ModuleDescriptor(BaseModel):
    """Metadata describing one registered AMG-DM functional module."""

    module_name: str
    responsibility: str
    phase: str
    available: bool = True
    unavailable_reason: Optional[str] = None
    supported_actions: List[str] = Field(default_factory=list)
