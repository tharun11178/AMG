"""Multi-factor stochastic manufacturing observation generator for ML development."""

import math
import random
from typing import Any, Dict, List

_PROCESS_UNIT_MINUTES: Dict[str, float] = {
    "PRC001": 0.85,
    "PRC002": 1.85,
    "PRC003": 2.30,
    "PRC004": 1.15,
    "PRC005": 1.65,
    "PRC006": 0.65,
}

_REGIMES: List[Dict[str, Any]] = [
    {"name": "normal", "workload_range": (0.20, 0.55), "tool_range": (0.70, 0.99), "shift": "SHIFT_1", "time_mult": 1.00},
    {"name": "high_congestion", "workload_range": (0.65, 0.95), "tool_range": (0.55, 0.90), "shift": "SHIFT_1", "time_mult": 1.08},
    {"name": "worn_tool", "workload_range": (0.35, 0.75), "tool_range": (0.20, 0.52), "shift": "SHIFT_2", "time_mult": 1.12},
    {"name": "rush_shift", "workload_range": (0.55, 0.88), "tool_range": (0.40, 0.85), "shift": "SHIFT_2", "time_mult": 1.04},
]


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def generate_observations(
    num_observations: int,
    num_scenarios: int,
    orders: List[Dict[str, Any]],
    products: List[Dict[str, Any]],
    materials: List[Dict[str, Any]],
    machines: List[Dict[str, Any]],
    operations: List[Dict[str, Any]],
    compatibility: List[Dict[str, Any]],
    tools: List[Dict[str, Any]],
    rng: random.Random,
) -> List[Dict[str, Any]]:
    """Generate observations records with multi-factor non-linear stochastic targets."""
    orders_map = {str(r["order_id"]): r for r in orders}
    products_map = {str(r["product_id"]): r for r in products}
    materials_map = {str(r["material_id"]): r for r in materials}
    machines_map = {str(r["machine_id"]): r for r in machines}
    tools_map = {str(r["tool_id"]): r for r in tools}
    ops_map = {str(r["operation_id"]): r for r in operations}

    compat_pairs = [row for row in compatibility if row["compatible"] is True]
    if not compat_pairs:
        raise ValueError("No compatible operation-machine pairs available for observation generation.")

    scenario_ids = [f"SC{idx:03d}" for idx in range(1, num_scenarios + 1)]
    scenario_regimes = {sc_id: _REGIMES[idx % len(_REGIMES)] for idx, sc_id in enumerate(scenario_ids)}

    rows: List[Dict[str, Any]] = []
    for obs_idx in range(1, num_observations + 1):
        pair = rng.choice(compat_pairs)
        op_id = str(pair["operation_id"])
        machine_id = str(pair["machine_id"])
        compat_score = float(pair["compatibility_score"])

        op = ops_map[op_id]
        order = orders_map[str(op["order_id"])]
        product = products_map[str(order["product_id"])]
        material = materials_map[str(product["material_id"])]
        machine = machines_map[machine_id]
        tool = tools_map.get(str(op["required_tool_id"])) if op["required_tool_id"] else None

        scenario_id = scenario_ids[(obs_idx - 1) % len(scenario_ids)]
        regime = scenario_regimes[scenario_id]

        process_id = str(op["process_id"])
        quantity = int(order["quantity"])
        batch_size = int(op["batch_size"]) if op["batch_size"] is not None else quantity
        complexity = int(op["operation_complexity"])
        hardness = float(material["hardness"])
        speed_factor = float(machine["speed_factor"])
        hourly_cost = float(machine["hourly_cost"])
        power_kw = float(machine["power_kw"])
        machine_age = int(machine["machine_age"]) if machine["machine_age"] is not None else 5

        base_tool_cond = float(tool["condition_score"]) if tool is not None else 0.90
        t_low, t_high = regime["tool_range"]
        tool_condition = round(_clamp(0.3 * base_tool_cond + 0.7 * rng.uniform(t_low, t_high), 0.15, 1.0), 2)

        w_low, w_high = regime["workload_range"]
        machine_workload = round(rng.uniform(w_low, w_high), 2)
        setup_time = float(op["setup_time"])
        shift = str(regime["shift"])

        # Non-linear multi-factor simulated physics (avoiding trivial single deterministic formula)
        base_unit_min = _PROCESS_UNIT_MINUTES.get(process_id, 1.5)
        hardness_factor = (hardness / 100.0) ** 0.42
        complexity_factor = complexity ** 1.18
        learning_factor = max(0.75, batch_size ** (-0.08))
        wear_penalty = 1.0 + 0.48 * (max(0.0, 0.70 - tool_condition) ** 1.45)
        congestion_penalty = 1.0 + 0.28 * (machine_workload ** 2)
        compat_penalty = 1.0 + 0.35 * (1.0 - compat_score)
        regime_mult = float(regime["time_mult"])

        active_cut_time = (
            quantity
            * base_unit_min
            * hardness_factor
            * (0.65 + 0.16 * complexity_factor)
            * learning_factor
            * wear_penalty
            * congestion_penalty
            * compat_penalty
            * regime_mult
            / speed_factor
        )
        effective_setup = setup_time * (1.0 + 0.15 * machine_workload)
        noise_scale = 0.04 + 0.015 * complexity + 0.04 * (1.0 - tool_condition)
        time_noise = rng.lognormvariate(0.0, noise_scale)
        processing_time = round(max(1.0, (effective_setup + active_cut_time) * time_noise), 2)

        machine_run_cost = hourly_cost * (processing_time / 60.0)
        tool_wear_cost = (1.0 - tool_condition) * complexity * 22.0
        consumable_cost = (hardness / 120.0) * quantity * 1.15
        cost_noise = rng.gauss(1.0, 0.025)
        cost = round(max(1.0, (machine_run_cost + tool_wear_cost + consumable_cost) * cost_noise), 2)

        cut_duration = max(0.5, processing_time - effective_setup)
        spindle_load_factor = _clamp(
            0.55 + 0.18 * (hardness / 150.0) + 0.25 * (1.0 - tool_condition) + 0.10 * (complexity / 5.0),
            0.45,
            1.25,
        )
        active_energy = power_kw * spindle_load_factor * (cut_duration / 60.0)
        idle_setup_energy = power_kw * 0.25 * (effective_setup / 60.0)
        energy_noise = rng.gauss(1.0, 0.03)
        energy_kwh = round(max(0.05, (active_energy + idle_setup_energy) * energy_noise), 3)

        defect_logit = (
            -4.1
            + 3.6 * max(0.0, 0.65 - tool_condition)
            + 0.48 * max(0, complexity - 2)
            + 0.85 * max(0.0, (hardness - 150.0) / 100.0)
            + 1.35 * max(0.0, machine_workload - 0.65)
            + 1.40 * max(0.0, 0.85 - compat_score)
            + 0.06 * max(0, machine_age - 5)
        )
        quality_label = 1 if rng.random() < _sigmoid(defect_logit) else 0

        rows.append(
            {
                "observation_id": f"OBS{obs_idx:05d}",
                "operation_id": op_id,
                "scenario_id": scenario_id,
                "process_id": process_id,
                "machine_id": machine_id,
                "machine_type": str(machine["machine_type"]),
                "product_id": str(order["product_id"]),
                "material_id": str(product["material_id"]),
                "quantity": quantity,
                "complexity": complexity,
                "material_hardness": hardness,
                "machine_speed_factor": speed_factor,
                "machine_hourly_cost": hourly_cost,
                "machine_power_kw": power_kw,
                "tool_condition": tool_condition,
                "machine_workload": machine_workload,
                "setup_time": setup_time,
                "batch_size": batch_size,
                "shift": shift,
                "processing_time": processing_time,
                "cost": cost,
                "energy_kwh": energy_kwh,
                "quality_label": quality_label,
            }
        )

    return rows
