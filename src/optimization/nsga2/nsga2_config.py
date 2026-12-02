"""Configuration dataclass for Phase 12 NSGA-II Multi-Objective FJSP Optimization."""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

OBJECTIVE_NAMES: Tuple[str, ...] = (
    "makespan",
    "total_tardiness",
    "total_cost",
    "total_energy",
)

OBJECTIVE_UNITS: Dict[str, str] = {
    "makespan": "minutes",
    "total_tardiness": "minutes",
    "total_cost": "INR",
    "total_energy": "kWh",
}


@dataclass(frozen=True)
class NSGA2Config:
    """Configurable experimental settings for NSGA-II optimization."""

    dataset_version: str = "v1"
    scenario_id: str = "SC001"
    population_size: int = 50
    generations: int = 100
    crossover_probability: float = 0.80
    mutation_probability: float = 0.15
    selection_method: str = "tournament"
    tournament_size: int = 2
    random_seed: int = 42
    processing_time_source: str = "ml_selected"
    max_runtime_seconds: Optional[float] = None
    seed_with_heuristics: bool = True
    algorithm_version: str = "nsga2-v1.0-phase12"
    experiment_id: Optional[str] = None
    selected_ml_dir: Path = Path("artifacts/ml_models/selected")
    graph_json_path: Path = Path("artifacts/manufacturing_graph/graph.json")
    schema_dir: Path = Path("data/schemas")
    processed_dir: Optional[Path] = None
    processed_output_dir: Path = Path("data/processed/optimization/phase12")
    artifacts_output_dir: Path = Path("artifacts/optimization/phase12")
    shift: str = "SHIFT_1"
    default_workload: float = 0.45

    def __post_init__(self) -> None:
        if self.population_size < 4:
            raise ValueError(f"population_size must be >= 4, got {self.population_size}.")
        if self.generations < 1:
            raise ValueError(f"generations must be >= 1, got {self.generations}.")
        if not (0.0 <= self.crossover_probability <= 1.0):
            raise ValueError("crossover_probability must be in [0.0, 1.0].")
        if not (0.0 <= self.mutation_probability <= 1.0):
            raise ValueError("mutation_probability must be in [0.0, 1.0].")
        if self.selection_method != "tournament":
            raise ValueError(f"Unsupported selection_method {self.selection_method!r}; expected 'tournament'.")
        if self.tournament_size < 2:
            raise ValueError("tournament_size must be >= 2.")
        if self.processing_time_source not in ("ml_selected", "phase7_estimator", "fallback"):
            raise ValueError(f"Unsupported processing_time_source: {self.processing_time_source!r}")

    @property
    def resolved_experiment_id(self) -> str:
        return self.experiment_id if self.experiment_id else f"NSGA2_{self.dataset_version}_S{self.random_seed}"

    @property
    def resolved_processed_dir(self) -> Path:
        return self.processed_dir if self.processed_dir is not None else Path("data/processed") / self.dataset_version

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        for key in (
            "selected_ml_dir",
            "graph_json_path",
            "schema_dir",
            "processed_dir",
            "processed_output_dir",
            "artifacts_output_dir",
        ):
            raw[key] = str(raw[key]) if raw[key] is not None else None
        raw["experiment_id"] = self.resolved_experiment_id
        return raw
