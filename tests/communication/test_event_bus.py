"""Unit tests for deterministic in-process EventBus."""

from src.communication.event_bus import EventBus
from src.communication.event_models import CommunicationEvent


def test_fifo_ordering_and_wildcard_delivery():
    bus = EventBus(logger=None)
    trace = []

    bus.subscribe("DATASET_VALIDATED", lambda e: trace.append(("first", e.sequence_number, e.event_type)))
    bus.subscribe("DATASET_VALIDATED", lambda e: trace.append(("second", e.sequence_number, e.event_type)))
    bus.subscribe("*", lambda e: trace.append(("wildcard", e.sequence_number, e.event_type)))

    e1 = bus.publish(CommunicationEvent(event_type="DATASET_VALIDATED", source_module="data_validation"))
    e2 = bus.publish(CommunicationEvent(event_type="GRAPH_CREATED", source_module="manufacturing_genome"))

    assert e1.sequence_number == 1
    assert e2.sequence_number == 2
    assert trace == [
        ("first", 1, "DATASET_VALIDATED"),
        ("second", 1, "DATASET_VALIDATED"),
        ("wildcard", 1, "DATASET_VALIDATED"),
        ("wildcard", 2, "GRAPH_CREATED"),
    ]
    assert len(bus.list_events("DATASET_VALIDATED")) == 1
