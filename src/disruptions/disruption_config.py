"""Configuration dataclass for Phase 13 Manufacturing Disruption Simulation."""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Tuple

SUPPORTED_INTERRUPTION_POLICIES: Tuple[str, ...] = (
    "PREEMPTIVE_RESUME",
    "NON_PREEMPTIVE",
    "RESTART",
)

SUPPORTED_EVENT_TYPES: Tuple[str, ...] = (
    "MACHINE_BREAKDOWN",
    "MACHINE_DOWNTIME",
    "MAINTENANCE",
    "PROCESSING_DELAY",
)

DEFERRED_EVENT_TYPES: Tuple[str, ...] = (
    "MATERIAL_SHORTAGE",
    "TOOL_FAILURE",
)

SUPPORTED_SEVERITIES: Tuple[str, ...] = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


@dataclass(frozen=True)
class DisruptionConfig:
    """Reproducible settings controlling disruption simulation and interruption policies."""

    dataset_version: str = "v1"
    scenario_id: str = "SC001"
    experiment_id: str = "DISR_EXP_01"
    schedule_source: str = "phase11_ga"  # "phase11_ga" | "phase12_pareto" | "phase7_fcfs"
    interruption_policy: str = "PREEMPTIVE_RESUME"
    recovery_prep_ratio: float = 0.15  # fraction of outage spent in RECOVERING state before IDLE
    random_seed: int = 42
    schema_dir: Path = Path("data/schemas")
    processed_dir: Path = Path("data/processed/v1")
    graph_json_path: Path = Path("artifacts/manufacturing_graph/graph.json")
    phase11_best_schedule_json: Path = Path("artifacts/optimization/phase11/best_schedules/best_ga_schedule.json")
    phase12_pareto_json: Path = Path("artifacts/optimization/phase12/pareto_schedules/pareto_front_schedules.json")
    phase12_solution_id: str = "NSGA2_v1_S404_PF01"
    processed_output_dir: Path = Path("data/processed/disruptions/phase13")
    report_output_dir: Path = Path("data/reports/disruptions/phase13")

    def __post_init__(self) -> None:
        if self.interruption_policy not in SUPPORTED_INTERRUPTION_POLICIES:
            raise ValueError(
                f"Unsupported interruption_policy {self.interruption_policy!r}; expected {SUPPORTED_INTERRUPTION_POLICIES}."
            )
        if not (0.0 <= self.recovery_prep_ratio <= 0.5):
            raise ValueError("recovery_prep_ratio must be in [0.0, 0.5].")

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        for key in (
            "schema_dir",
            "processed_dir",
            "graph_json_path",
            "phase11_best_schedule_json",
            "phase12_pareto_json",
            "processed_output_dir",
            "report_output_dir",
        ):
            raw[key] = str(raw[key])
        return raw
