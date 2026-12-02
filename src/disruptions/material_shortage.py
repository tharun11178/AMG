"""Material shortage dependency inspector and documented Phase 13 deferral boundary."""

from typing import Any, Dict, List


class DeferredDisruptionSupportError(NotImplementedError):
    """Raised if execution is attempted for a deferred disruption lacking V1 inventory schema support."""


MATERIAL_SHORTAGE_STATUS = {
    "event_type": "MATERIAL_SHORTAGE",
    "implementation_status": "DEFERRED",
    "reason": (
        "V1 data schema lacks raw-material stock quantities, replenishment lead times, "
        "and buffer depletion tracking; dependency lookup via order->product->material is supported."
    ),
}


def find_operations_requiring_material(
    material_id: str,
    operations: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
    products: Dict[str, Dict[str, Any]],
) -> List[str]:
    """Identify operations linked to material_id via order -> product -> material_id."""
    affected: List[str] = []
    for op_id, op in sorted(operations.items()):
        order = orders.get(str(op["order_id"]))
        if not order:
            continue
        prod = products.get(str(order["product_id"]))
        if prod and str(prod["material_id"]) == material_id:
            affected.append(op_id)
    return affected
