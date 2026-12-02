"""Orchestrator for the AMG-DM Phase 4 synthetic manufacturing dataset generator."""

import argparse
import random
from typing import Any, Dict, List, Tuple

from src.data_generation.compatibility import generate_machine_compatibility
from src.data_generation.config import GeneratorConfig, get_preset_config
from src.data_generation.events import generate_machine_events
from src.data_generation.export import export_datasets_to_csv
from src.data_generation.master_data import generate_master_data
from src.data_generation.observations import generate_observations
from src.data_generation.operations import generate_operations
from src.data_generation.orders import generate_orders
from src.data_generation.precedence import generate_operation_precedence
from src.data_generation.validation import ValidationReport, validate_datasets


def generate_all_datasets(config: GeneratorConfig) -> Dict[str, List[Dict[str, Any]]]:
    """Generate all 11 synthetic datasets in memory using a deterministic RNG seed."""
    rng = random.Random(config.random_seed)

    master = generate_master_data(config, rng)
    orders = generate_orders(config.num_orders, master["products"], rng)
    operations = generate_operations(
        orders=orders,
        products=master["products"],
        tools=master["tools"],
        min_ops=config.min_operations_per_order,
        max_ops=config.max_operations_per_order,
        rng=rng,
    )
    precedence = generate_operation_precedence(
        operations=operations,
        allow_branching=config.allow_branching_precedence,
    )
    compatibility = generate_machine_compatibility(
        operations=operations,
        machines=master["machines"],
        rng=rng,
    )
    observations = generate_observations(
        num_observations=config.num_observations,
        num_scenarios=config.num_scenarios,
        orders=orders,
        products=master["products"],
        materials=master["materials"],
        machines=master["machines"],
        operations=operations,
        compatibility=compatibility,
        tools=master["tools"],
        rng=rng,
    )
    events = generate_machine_events(
        num_events=config.num_disruption_events,
        num_scenarios=config.num_scenarios,
        machines=master["machines"],
        rng=rng,
    )

    return {
        "machines": master["machines"],
        "materials": master["materials"],
        "processes": master["processes"],
        "tools": master["tools"],
        "products": master["products"],
        "orders": orders,
        "operations": operations,
        "operation_precedence": precedence,
        "operation_machine_compatibility": compatibility,
        "observations": observations,
        "machine_events": events,
    }


def run_generation_pipeline(
    config: GeneratorConfig,
    export: bool = True,
) -> Tuple[Dict[str, List[Dict[str, Any]]], ValidationReport]:
    """Generate datasets, run automated validation, and export CSVs only if valid."""
    datasets = generate_all_datasets(config)
    report = validate_datasets(datasets, config)
    if not report.is_valid:
        raise ValueError(f"Generated dataset failed validation: {report.errors}")
    if export:
        export_datasets_to_csv(datasets, config, report)
    return datasets, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate AMG-DM synthetic manufacturing dataset.")
    parser.add_argument("--version", default="v1", choices=["v1", "v2", "v3"], help="Dataset tier preset.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    args = parser.parse_args()

    cfg = get_preset_config(version=args.version, random_seed=args.seed)
    _, report = run_generation_pipeline(cfg, export=True)
    print(f"Generated '{cfg.dataset_version}' (seed={cfg.random_seed}) -> {cfg.output_dir}")
    print(f"Validation passed={report.is_valid}; checks={len(report.checks_run)}; rows={report.row_counts}")


if __name__ == "__main__":
    main()
