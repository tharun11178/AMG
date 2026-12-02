"""Configuration definitions and version presets for the AMG-DM synthetic data generator."""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict


@dataclass(frozen=True)
class GeneratorConfig:
    """Configurable parameters controlling synthetic dataset generation.

    Attributes:
        dataset_version: Dataset scale tag ("v1", "v2", or "v3").
        random_seed: Explicit seed for deterministic NumPy RNG generation.
        num_machines: Number of machines to generate (V1 baseline = 4).
        num_products: Number of distinct product types (V1 baseline = 5).
        num_orders: Number of customer orders to generate (V1 baseline = 5).
        min_operations_per_order: Minimum routing operations per order.
        max_operations_per_order: Maximum routing operations per order.
        num_observations: Number of ML observation rows to generate.
        num_disruption_events: Number of machine/disruption events to generate.
        num_scenarios: Number of distinct scenario IDs across observations/events.
        allow_branching_precedence: Whether to include parallel/branching DAG routes.
        output_dir: Destination root directory for CSV export.
        schema_dir: Directory containing Phase 3 JSON Schema files.
    """

    dataset_version: str = "v1"
    random_seed: int = 42
    num_machines: int = 4
    num_products: int = 5
    num_orders: int = 5
    min_operations_per_order: int = 4
    max_operations_per_order: int = 8
    num_observations: int = 150
    num_disruption_events: int = 15
    num_scenarios: int = 10
    allow_branching_precedence: bool = False
    output_dir: Path = Path("data/synthetic/v1")
    schema_dir: Path = Path("data/schemas")

    def __post_init__(self) -> None:
        if self.num_machines < 4:
            raise ValueError("num_machines must be at least 4 to cover core FJSP processes.")
        if self.num_products < 1:
            raise ValueError("num_products must be at least 1.")
        if self.num_orders < 1:
            raise ValueError("num_orders must be at least 1.")
        if self.min_operations_per_order < 1 or self.max_operations_per_order < self.min_operations_per_order:
            raise ValueError("Invalid operations-per-order bounds.")
        if self.num_observations < 1:
            raise ValueError("num_observations must be at least 1.")
        if self.num_disruption_events < 0:
            raise ValueError("num_disruption_events cannot be negative.")
        if self.num_scenarios < 1:
            raise ValueError("num_scenarios must be at least 1.")

    def to_dict(self) -> Dict[str, object]:
        """Serialize configuration with stringified paths for manifests."""
        payload = asdict(self)
        payload["output_dir"] = str(self.output_dir)
        payload["schema_dir"] = str(self.schema_dir)
        return payload


def get_preset_config(version: str = "v1", random_seed: int = 42) -> GeneratorConfig:
    """Return preset configuration for V1 (debug), V2 (development), or V3 (research)."""
    normalized = version.lower().strip()
    if normalized == "v1":
        return GeneratorConfig(
            dataset_version="v1",
            random_seed=random_seed,
            num_machines=4,
            num_products=5,
            num_orders=5,
            min_operations_per_order=4,
            max_operations_per_order=8,
            num_observations=150,
            num_disruption_events=15,
            num_scenarios=10,
            allow_branching_precedence=False,
            output_dir=Path("data/synthetic/v1"),
        )
    if normalized == "v2":
        return GeneratorConfig(
            dataset_version="v2",
            random_seed=random_seed,
            num_machines=10,
            num_products=8,
            num_orders=100,
            min_operations_per_order=4,
            max_operations_per_order=8,
            num_observations=5000,
            num_disruption_events=180,
            num_scenarios=100,
            allow_branching_precedence=True,
            output_dir=Path("data/synthetic/v2"),
        )
    if normalized == "v3":
        return GeneratorConfig(
            dataset_version="v3",
            random_seed=random_seed,
            num_machines=18,
            num_products=15,
            num_orders=800,
            min_operations_per_order=4,
            max_operations_per_order=8,
            num_observations=30000,
            num_disruption_events=600,
            num_scenarios=500,
            allow_branching_precedence=True,
            output_dir=Path("data/synthetic/v3"),
        )
    raise ValueError(f"Unsupported dataset version preset: {version!r}")
