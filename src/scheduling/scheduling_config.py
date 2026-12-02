"""Configuration dataclass for the Phase 7 Basic Scheduling Engine."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

SUPPORTED_ALGORITHMS = ("FCFS", "SPT", "EDD", "PRIORITY")
SUPPORTED_MACHINE_STRATEGIES = ("earliest_completion_time", "earliest_available_machine")


@dataclass(frozen=True)
class SchedulingConfig:
    """Configuration controlling baseline schedule generation and export."""

    dataset_version: str = "v1"
    algorithm: str = "FCFS"
    machine_strategy: str = "earliest_completion_time"
    scenario_id: str = "SC001"
    schedule_id: str = "SCH001"
    schedule_version: int = 1
    random_seed: int = 42
    processed_dir: Optional[Path] = None
    graph_json_path: Path = Path("artifacts/manufacturing_graph/graph.json")
    schema_dir: Path = Path("data/schemas")
    output_dir: Optional[Path] = None
    report_dir: Path = Path("data/reports/scheduling")
    generate_gantt: bool = True

    def __post_init__(self) -> None:
        if self.algorithm.upper() not in SUPPORTED_ALGORITHMS:
            raise ValueError(f"Unsupported algorithm {self.algorithm!r}; expected one of {SUPPORTED_ALGORITHMS}.")
        if self.machine_strategy not in SUPPORTED_MACHINE_STRATEGIES:
            raise ValueError(
                f"Unsupported machine_strategy {self.machine_strategy!r}; expected one of {SUPPORTED_MACHINE_STRATEGIES}."
            )

    @property
    def resolved_processed_dir(self) -> Path:
        return self.processed_dir if self.processed_dir is not None else Path("data/processed") / self.dataset_version

    @property
    def resolved_output_dir(self) -> Path:
        return (
            self.output_dir
            if self.output_dir is not None
            else Path("data/processed/schedules") / self.dataset_version
        )
