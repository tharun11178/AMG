"""Unit tests for CommunicationManager & SQLite persistence using isolated temp DB."""

import sqlite3

from src.communication.communication_manager import CommunicationManager
from src.communication.config import CommunicationConfig
from src.communication.message_models import CommunicationRequest, ResponseStatus


def test_sqlite_request_and_event_persistence(tmp_path):
    db_file = tmp_path / "test_comm.db"
    cfg = CommunicationConfig(sqlite_log_path=db_file, enable_sqlite_logging=True)
    mgr = CommunicationManager(config=cfg, register_defaults=False)

    mgr.registry.register_module(
        "ping_service",
        "Echo test",
        "Unit",
        lambda action, payload: {"pong": payload.get("n", 1)},
        supported_actions=["ping"],
    )
    resp = mgr.send_request(
        CommunicationRequest(source_module="tester", target_module="ping_service", action="ping", payload={"n": 7})
    )
    assert resp.status == ResponseStatus.SUCCESS
    assert resp.result["pong"] == 7

    evt = mgr.publish_event("DATASET_VALIDATED", "tester", payload={"rows": 25})
    assert evt.sequence_number == 1

    with sqlite3.connect(db_file) as conn:
        req_count = conn.execute("SELECT COUNT(*) FROM request_logs").fetchone()[0]
        evt_count = conn.execute("SELECT COUNT(*) FROM event_logs").fetchone()[0]
    assert req_count == 1
    assert evt_count == 1
