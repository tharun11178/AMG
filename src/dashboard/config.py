"""Configuration, security path bounds, provenance tags, and theme palette for AMG-DM Phase 15."""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]

ALLOWED_DATA_ROOTS: Tuple[Path, ...] = (
    PROJECT_ROOT / "data",
    PROJECT_ROOT / "artifacts",
    PROJECT_ROOT / "docs",
)

PROVENANCE_TAGS: Dict[str, str] = {
    "historical": "Generated / Validated Data",
    "predicted": "ML Model Prediction",
    "simulated": "Simulated Execution",
    "optimized": "Optimized Schedule",
    "experiment": "Experimental Research Output",
}

THEME_PALETTE: Dict[str, str] = {
    "bg_page": "#f8fafc",
    "bg_card": "#ffffff",
    "primary_dark_blue": "#1e3a8a",
    "secondary_light_blue": "#dbeafe",
    "accent_blue": "#2563eb",
    "success_bg": "#dcfce7",
    "success_fg": "#166534",
    "warning_bg": "#fef3c7",
    "warning_fg": "#92400e",
    "danger_bg": "#fee2e2",
    "danger_fg": "#991b1b",
    "border": "#cbd5e1",
    "text_main": "#0f172a",
    "text_muted": "#475569",
}


@dataclass(frozen=True)
class DashboardConfig:
    """Centralized immutable configuration pointing to verified Phases 1-14 paths."""

    project_root: Path = PROJECT_ROOT
    dataset_version: str = "v1"
    schema_dir: Path = PROJECT_ROOT / "data" / "schemas"
    processed_v1_dir: Path = PROJECT_ROOT / "data" / "processed" / "v1"
    validation_reports_dir: Path = PROJECT_ROOT / "data" / "reports"
    graph_json_path: Path = PROJECT_ROOT / "artifacts" / "manufacturing_graph" / "graph.json"
    ml_models_dir: Path = PROJECT_ROOT / "artifacts" / "ml_models"
    ml_selected_dir: Path = PROJECT_ROOT / "artifacts" / "ml_models" / "selected"
    ml_reports_dir: Path = PROJECT_ROOT / "artifacts" / "ml_reports"
    schedules_v1_dir: Path = PROJECT_ROOT / "data" / "processed" / "schedules" / "v1"
    scheduling_reports_dir: Path = PROJECT_ROOT / "data" / "reports" / "scheduling"
    simulation_v1_dir: Path = PROJECT_ROOT / "data" / "processed" / "simulation" / "v1"
    simulation_reports_dir: Path = PROJECT_ROOT / "data" / "reports" / "simulation"
    phase11_data_dir: Path = PROJECT_ROOT / "data" / "processed" / "optimization" / "phase11"
    phase11_artifacts_dir: Path = PROJECT_ROOT / "artifacts" / "optimization" / "phase11"
    phase12_data_dir: Path = PROJECT_ROOT / "data" / "processed" / "optimization" / "phase12"
    phase12_artifacts_dir: Path = PROJECT_ROOT / "artifacts" / "optimization" / "phase12"
    phase13_data_dir: Path = PROJECT_ROOT / "data" / "processed" / "disruptions" / "phase13"
    phase13_reports_dir: Path = PROJECT_ROOT / "data" / "reports" / "disruptions" / "phase13"
    phase14_data_dir: Path = PROJECT_ROOT / "data" / "processed" / "rescheduling" / "phase14"
    phase14_artifacts_dir: Path = PROJECT_ROOT / "artifacts" / "rescheduling" / "phase14"
    dashboard_export_dir: Path = PROJECT_ROOT / "artifacts" / "dashboard" / "exports"
    research_question: str = (
        "Can a graph-guided selective rescheduling framework improve manufacturing recovery "
        "after disruptions while reducing unnecessary schedule changes compared with traditional "
        "full rescheduling approaches?"
    )


DEFAULT_CONFIG = DashboardConfig()
