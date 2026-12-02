"""Unit tests for ModuleServiceRegistry."""

import pytest

from src.communication.service_registry import ModuleServiceRegistry


def test_register_list_and_toggle_availability():
    reg = ModuleServiceRegistry()
    reg.register_module(
        module_name="mock_mod",
        responsibility="Mock unit test handler",
        phase="Test",
        handler=lambda act, pay: {"echo": pay},
        supported_actions=["ping"],
    )
    assert reg.has_module("mock_mod")
    assert reg.is_available("mock_mod")
    assert len(reg.list_modules()) == 1

    reg.set_availability("mock_mod", False, reason="Simulated maintenance")
    assert reg.is_available("mock_mod") is False
    assert reg.get_module("mock_mod").descriptor.unavailable_reason == "Simulated maintenance"

    with pytest.raises(KeyError):
        reg.set_availability("nonexistent", True)
