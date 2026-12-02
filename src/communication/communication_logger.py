"""Traceable Python + SQLite persistent communication and event logger."""

from collections import deque
import json
import logging
from pathlib import Path
import sqlite3
from typing import Any, Deque, Dict, List, Optional

from src.communication.config import CommunicationConfig
from src.communication.event_models import CommunicationEvent
from src.communication.message_models import CommunicationRequest, CommunicationResponse


class CommunicationLogger:
    """Logs requests, responses, events, and exceptions to Python logging + SQLite + memory."""

    def __init__(self, config: Optional[CommunicationConfig] = None) -> None:
        self.config = config or CommunicationConfig()
        self._py_logger = logging.getLogger("amgdm.communication")
        if not self._py_logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s"))
            self._py_logger.addHandler(handler)
            self._py_logger.setLevel(logging.INFO)

        self._request_logs: Deque[Dict[str, Any]] = deque(maxlen=self.config.max_log_history)
        self._event_logs: Deque[Dict[str, Any]] = deque(maxlen=self.config.max_event_history)
        self._db_path: Optional[Path] = (
            self.config.sqlite_log_path if self.config.enable_sqlite_logging else None
        )
        if self._db_path is not None:
            self._init_sqlite(self._db_path)

    def _init_sqlite(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS request_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL,
                    source_module TEXT NOT NULL,
                    target_module TEXT NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    error_code TEXT,
                    error_message TEXT,
                    timestamp TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    result_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS event_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL,
                    sequence_number INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    source_module TEXT NOT NULL,
                    scenario_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def log_exchange(
        self,
        request: CommunicationRequest,
        response: CommunicationResponse,
    ) -> None:
        record = {
            "request_id": request.request_id,
            "source_module": request.source_module,
            "target_module": request.target_module,
            "action": request.action,
            "status": response.status.value,
            "error_code": response.error.code if response.error else None,
            "error_message": response.error.message if response.error else None,
            "timestamp": response.timestamp.isoformat(),
        }
        self._request_logs.append(record)
        level = logging.INFO if response.status.value in ("SUCCESS", "FALLBACK") else logging.WARNING
        self._py_logger.log(
            level,
            "REQ %s %s -> %s.%s [%s]%s",
            request.request_id,
            request.source_module,
            request.target_module,
            request.action,
            response.status.value,
            f" ({response.error.code}: {response.error.message})" if response.error else "",
        )
        if self._db_path is not None:
            try:
                with sqlite3.connect(self._db_path) as conn:
                    conn.execute(
                        """
                        INSERT INTO request_logs
                        (request_id, source_module, target_module, action, status, error_code, error_message, timestamp, payload_json, result_json)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            request.request_id,
                            request.source_module,
                            request.target_module,
                            request.action,
                            response.status.value,
                            record["error_code"],
                            record["error_message"],
                            record["timestamp"],
                            json.dumps(request.payload, default=str)[:4000],
                            json.dumps(response.result, default=str)[:4000],
                        ),
                    )
                    conn.commit()
            except Exception as exc:
                self._py_logger.error("Failed persisting SQLite request log: %s", exc)

    def log_event(self, event: CommunicationEvent) -> None:
        record = {
            "event_id": event.event_id,
            "sequence_number": event.sequence_number,
            "event_type": event.event_type,
            "source_module": event.source_module,
            "scenario_id": event.scenario_id,
            "timestamp": event.timestamp.isoformat(),
            "payload": event.payload,
        }
        self._event_logs.append(record)
        self._py_logger.info(
            "EVT #%d %s (%s) from %s [scenario=%s]",
            event.sequence_number,
            event.event_type,
            event.event_id,
            event.source_module,
            event.scenario_id,
        )
        if self._db_path is not None:
            try:
                with sqlite3.connect(self._db_path) as conn:
                    conn.execute(
                        """
                        INSERT INTO event_logs
                        (event_id, sequence_number, event_type, source_module, scenario_id, timestamp, payload_json)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            event.event_id,
                            event.sequence_number,
                            event.event_type,
                            event.source_module,
                            event.scenario_id,
                            record["timestamp"],
                            json.dumps(event.payload, default=str)[:4000],
                        ),
                    )
                    conn.commit()
            except Exception as exc:
                self._py_logger.error("Failed persisting SQLite event log: %s", exc)

    def log_exception(self, context: str, exc: Exception) -> None:
        self._py_logger.exception("%s: %s", context, exc)

    def get_recent_request_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        items = list(self._request_logs)
        return items[-limit:] if limit > 0 else items

    def get_recent_event_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        items = list(self._event_logs)
        return items[-limit:] if limit > 0 else items
