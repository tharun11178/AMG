"""Configuration for the AMG-DM Centralized Communication Layer."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class CommunicationConfig:
    """Settings controlling service registry, SQLite log persistence, and validation."""

    project_root: Path = PROJECT_ROOT
    schema_dir: Path = PROJECT_ROOT / "data" / "schemas"
    processed_v1_dir: Path = PROJECT_ROOT / "data" / "processed" / "v1"
    synthetic_v1_dir: Path = PROJECT_ROOT / "data" / "synthetic" / "v1"
    graph_json_path: Path = PROJECT_ROOT / "artifacts" / "manufacturing_graph" / "graph.json"
    selected_ml_dir: Path = PROJECT_ROOT / "artifacts" / "ml_models" / "selected"
    sqlite_log_path: Optional[Path] = PROJECT_ROOT / "artifacts" / "communication" / "communication_logs.db"
    default_timeout_seconds: float = 30.0
    max_event_history: int = 500
    max_log_history: int = 1000
    enable_sqlite_logging: bool = True
