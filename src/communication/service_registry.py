"""Module Service Registry managing availability, metadata, and handler lookup."""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from src.communication.message_models import ModuleDescriptor

ActionHandler = Callable[[str, Dict[str, Any]], Dict[str, Any]]


@dataclass
class RegisteredModule:
    descriptor: ModuleDescriptor
    handler: ActionHandler


class ModuleServiceRegistry:
    """Centralized directory of AMG-DM functional modules and health availability."""

    def __init__(self) -> None:
        self._modules: Dict[str, RegisteredModule] = {}

    def register_module(
        self,
        module_name: str,
        responsibility: str,
        phase: str,
        handler: ActionHandler,
        supported_actions: Optional[List[str]] = None,
        available: bool = True,
        unavailable_reason: Optional[str] = None,
    ) -> ModuleDescriptor:
        """Register or replace an AMG-DM functional module entry."""
        desc = ModuleDescriptor(
            module_name=module_name.strip(),
            responsibility=responsibility,
            phase=phase,
            available=available,
            unavailable_reason=unavailable_reason,
            supported_actions=list(supported_actions or []),
        )
        self._modules[desc.module_name] = RegisteredModule(descriptor=desc, handler=handler)
        return desc

    def set_availability(
        self,
        module_name: str,
        available: bool,
        reason: Optional[str] = None,
    ) -> None:
        """Toggle runtime module availability cleanly (useful for fallback testing & fault drills)."""
        if module_name not in self._modules:
            raise KeyError(f"Unknown module {module_name!r}.")
        entry = self._modules[module_name]
        entry.descriptor = entry.descriptor.model_copy(
            update={"available": available, "unavailable_reason": None if available else (reason or "Marked unavailable")}
        )

    def has_module(self, module_name: str) -> bool:
        return module_name in self._modules

    def is_available(self, module_name: str) -> bool:
        return module_name in self._modules and self._modules[module_name].descriptor.available

    def get_module(self, module_name: str) -> Optional[RegisteredModule]:
        return self._modules.get(module_name)

    def list_modules(self) -> List[ModuleDescriptor]:
        return [self._modules[name].descriptor for name in sorted(self._modules)]
