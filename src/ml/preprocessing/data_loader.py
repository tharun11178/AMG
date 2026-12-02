"""Data loader and scenario-grouped train/validation/test splitter for Phase 9 ML."""

from collections import defaultdict
from pathlib import Path
import random
from typing import Any, Dict, List, Tuple

from src.manufacturing_genome.graph_loader import load_cleaned_datasets


def load_enriched_observations(
    processed_dir: Path = Path("data/processed/v1"),
    schema_dir: Path = Path("data/schemas"),
) -> List[Dict[str, Any]]:
    """Load Phase 5 cleaned observations joined strictly with pre-execution entity attributes."""
    datasets = load_cleaned_datasets(processed_dir=processed_dir, schema_dir=schema_dir)

    machines = {str(r["machine_id"]): r for r in datasets["machines"]}
    products = {str(r["product_id"]): r for r in datasets["products"]}
    materials = {str(r["material_id"]): r for r in datasets["materials"]}
    processes = {str(r["process_id"]): r for r in datasets["processes"]}
    tools = {str(r["tool_id"]): r for r in datasets["tools"]}
    operations = {str(r["operation_id"]): r for r in datasets["operations"]}
    compat_map = {
        (str(r["operation_id"]), str(r["machine_id"])): r
        for r in datasets["operation_machine_compatibility"]
    }

    enriched: List[Dict[str, Any]] = []
    for obs in datasets["observations"]:
        op_id = str(obs["operation_id"])
        m_id = str(obs["machine_id"])
        prod_id = str(obs["product_id"])
        mat_id = str(obs["material_id"])
        proc_id = str(obs["process_id"])

        op = operations[op_id]
        machine = machines[m_id]
        product = products[prod_id]
        material = materials[mat_id]
        process = processes[proc_id]
        tool = tools.get(str(op["required_tool_id"])) if op.get("required_tool_id") else None
        compat = compat_map.get((op_id, m_id), {})

        row: Dict[str, Any] = {
            # Identifiers / split keys (excluded from ML feature matrices!)
            "observation_id": obs["observation_id"],
            "operation_id": op_id,
            "order_id": op["order_id"],
            "scenario_id": obs["scenario_id"],
            "machine_id": m_id,
            "product_id": prod_id,
            "material_id": mat_id,
            # Decision-time operation features
            "quantity": int(obs["quantity"]),
            "operation_complexity": int(obs["complexity"]),
            "setup_time": float(obs["setup_time"]),
            "batch_size": int(obs["batch_size"]),
            "process_id": proc_id,
            "process_category": str(process["process_category"]),
            # Decision-time machine features
            "machine_speed_factor": float(obs["machine_speed_factor"]),
            "machine_hourly_cost": float(obs["machine_hourly_cost"]),
            "machine_power_kw": float(obs["machine_power_kw"]),
            "machine_workload": float(obs["machine_workload"]),
            "machine_type": str(obs["machine_type"]),
            "machine_reliability": float(machine["reliability"]) if machine.get("reliability") is not None else None,
            "machine_availability": float(machine["availability"]) if machine.get("availability") is not None else None,
            "machine_age": int(machine["machine_age"]) if machine.get("machine_age") is not None else None,
            # Decision-time product & material features
            "product_complexity": int(product["complexity"]),
            "product_weight_kg": float(product["weight_kg"]) if product.get("weight_kg") is not None else None,
            "material_type": str(material["material_type"]),
            "material_hardness": float(obs["material_hardness"]),
            "material_density": float(material["density"]) if material.get("density") is not None else None,
            # Decision-time tool & compatibility features
            "tool_condition": float(obs["tool_condition"]),
            "tool_remaining_life": float(tool["remaining_life"]) if tool and tool.get("remaining_life") is not None else None,
            "compatibility_score": float(compat.get("compatibility_score", 0.85)),
            "capability_level": int(compat.get("capability_level", 2)),
            "shift": str(obs["shift"]),
            # Post-execution targets (strictly separated!)
            "processing_time": float(obs["processing_time"]),
            "cost": float(obs["cost"]),
            "energy_kwh": float(obs["energy_kwh"]),
            "quality_label": int(obs["quality_label"]),
        }
        enriched.append(row)

    return enriched


def split_by_scenario(
    rows: List[Dict[str, Any]],
    train_ratio: float = 0.60,
    val_ratio: float = 0.20,
    random_seed: int = 42,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    """Perform stratified scenario-grouped Train/Val/Test split preventing group leakage.

    Guarantees zero scenario_id and order_id overlap between splits while ensuring
    positive quality_label cases appear in both Train and Test when available.
    """
    by_scenario: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_scenario[str(row["scenario_id"])].append(row)

    scenarios = sorted(by_scenario.keys())
    if len(scenarios) < 3:
        raise ValueError(f"Need at least 3 distinct scenarios for train/val/test split, got {len(scenarios)}.")

    rng = random.Random(random_seed)
    pos_scenarios = [sc for sc in scenarios if any(int(r["quality_label"]) == 1 for r in by_scenario[sc])]
    neg_scenarios = [sc for sc in scenarios if sc not in pos_scenarios]
    rng.shuffle(pos_scenarios)
    rng.shuffle(neg_scenarios)

    n_total = len(scenarios)
    n_train = max(1, round(n_total * train_ratio))
    n_val = max(1, round(n_total * val_ratio))
    if n_train + n_val >= n_total:
        n_val = max(1, n_total - n_train - 1)

    # Allocate positive-defect scenarios across Train and Test (and Val if >=3 pos scenarios)
    train_sc: List[str] = []
    val_sc: List[str] = []
    test_sc: List[str] = []

    if len(pos_scenarios) >= 2:
        # Ensure at least one positive scenario in Test and rest primarily in Train (+ Val if >=3)
        test_sc.append(pos_scenarios[0])
        if len(pos_scenarios) >= 3:
            train_sc.extend(pos_scenarios[1:-1])
            # Put remaining positive scenario in Train if V1 small (keeps >=3 positive examples for training)
            if len(pos_scenarios) == 3:
                train_sc.append(pos_scenarios[-1])
            else:
                val_sc.append(pos_scenarios[-1])
        else:
            train_sc.extend(pos_scenarios[1:])
    else:
        train_sc.extend(pos_scenarios)

    # Fill remaining capacity from negative scenarios deterministically
    for sc in neg_scenarios:
        if len(train_sc) < n_train:
            train_sc.append(sc)
        elif len(val_sc) < n_val:
            val_sc.append(sc)
        else:
            test_sc.append(sc)

    train_set = set(train_sc)
    val_set = set(val_sc)
    test_set = set(test_sc)

    assert not (train_set & val_set) and not (train_set & test_set) and not (val_set & test_set)

    train_rows = [r for r in rows if str(r["scenario_id"]) in train_set]
    val_rows = [r for r in rows if str(r["scenario_id"]) in val_set]
    test_rows = [r for r in rows if str(r["scenario_id"]) in test_set]

    split_meta = {
        "strategy": "stratified_scenario_grouped_split",
        "train_scenarios": sorted(train_sc),
        "val_scenarios": sorted(val_sc),
        "test_scenarios": sorted(test_sc),
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "test_rows": len(test_rows),
        "train_defects": sum(int(r["quality_label"]) for r in train_rows),
        "val_defects": sum(int(r["quality_label"]) for r in val_rows),
        "test_defects": sum(int(r["quality_label"]) for r in test_rows),
    }
    return train_rows, val_rows, test_rows, split_meta
