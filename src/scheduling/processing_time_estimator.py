"""Modular non-ML processing-time estimator using validated observations and deterministic fallback."""

from collections import defaultdict
from dataclasses import dataclass
import statistics
from typing import Any, Dict, List, Tuple

_PROCESS_FALLBACK_UNIT_MIN: Dict[str, float] = {
    "PRC001": 0.85,
    "PRC002": 1.85,
    "PRC003": 2.30,
    "PRC004": 1.15,
    "PRC005": 1.65,
    "PRC006": 0.65,
}


@dataclass(frozen=True)
class DurationEstimate:
    """Estimated duration with provenance distinguishing observed vs fallback values."""

    operation_id: str
    machine_id: str
    processing_time: float
    estimation_source: str  # "observed_exact_pair" | "observed_attribute_match" | "deterministic_fallback"
    fallback_used: bool
    sample_count: int


class ProcessingTimeEstimator:
    """Estimates operation processing times without training ML models.

    Lookup hierarchy:
    1. Exact historical (operation_id, machine_id) median from validated observations.
    2. Attribute-matched (process_id, machine_id, material_id, quantity) median.
    3. Deterministic engineering fallback formula (explicitly flagged).
    """

    def __init__(
        self,
        observations: List[Dict[str, Any]],
        operations: Dict[str, Dict[str, Any]],
        orders: Dict[str, Dict[str, Any]],
        products: Dict[str, Dict[str, Any]],
        materials: Dict[str, Dict[str, Any]],
        machines: Dict[str, Dict[str, Any]],
    ) -> None:
        self._operations = operations
        self._orders = orders
        self._products = products
        self._materials = materials
        self._machines = machines

        self._exact_pair_times: Dict[Tuple[str, str], List[float]] = defaultdict(list)
        self._attr_times: Dict[Tuple[str, str, str, int], List[float]] = defaultdict(list)

        for obs in observations:
            pt = float(obs["processing_time"])
            op_id = str(obs["operation_id"])
            m_id = str(obs["machine_id"])
            proc_id = str(obs["process_id"])
            mat_id = str(obs["material_id"])
            qty = int(obs["quantity"])
            self._exact_pair_times[(op_id, m_id)].append(pt)
            self._attr_times[(proc_id, m_id, mat_id, qty)].append(pt)

    def estimate(self, operation_id: str, machine_id: str) -> DurationEstimate:
        """Return positive processing time estimate and provenance for (operation_id, machine_id)."""
        exact_samples = self._exact_pair_times.get((operation_id, machine_id), [])
        if exact_samples:
            est = round(max(1.0, float(statistics.median(exact_samples))), 2)
            return DurationEstimate(
                operation_id=operation_id,
                machine_id=machine_id,
                processing_time=est,
                estimation_source="observed_exact_pair",
                fallback_used=False,
                sample_count=len(exact_samples),
            )

        op = self._operations[operation_id]
        order = self._orders[str(op["order_id"])]
        product = self._products[str(order["product_id"])]
        proc_id = str(op["process_id"])
        mat_id = str(product["material_id"])
        qty = int(order["quantity"])

        attr_samples = self._attr_times.get((proc_id, machine_id, mat_id, qty), [])
        if attr_samples:
            est = round(max(1.0, float(statistics.median(attr_samples))), 2)
            return DurationEstimate(
                operation_id=operation_id,
                machine_id=machine_id,
                processing_time=est,
                estimation_source="observed_attribute_match",
                fallback_used=False,
                sample_count=len(attr_samples),
            )

        # Deterministic documented fallback formula (no ML, no randomness)
        material = self._materials[mat_id]
        machine = self._machines[machine_id]
        hardness = float(material["hardness"])
        complexity = int(op["operation_complexity"])
        setup_time = float(op["setup_time"])
        speed_factor = float(machine["speed_factor"])

        unit_min = _PROCESS_FALLBACK_UNIT_MIN.get(proc_id, 1.5)
        hardness_factor = (hardness / 100.0) ** 0.42
        complexity_factor = 0.65 + 0.16 * (complexity ** 1.18)
        duration = round(max(1.0, setup_time + (qty * unit_min * hardness_factor * complexity_factor) / speed_factor), 2)

        return DurationEstimate(
            operation_id=operation_id,
            machine_id=machine_id,
            processing_time=duration,
            estimation_source="deterministic_fallback",
            fallback_used=True,
            sample_count=0,
        )
