"""Central configuration, feature definitions, target definitions, and leakage rules for Phase 9 ML."""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Tuple

# Identifiers and post-execution columns strictly forbidden as model input features.
FORBIDDEN_IDENTIFIER_COLUMNS: Tuple[str, ...] = (
    "observation_id",
    "operation_id",
    "order_id",
    "scenario_id",
    "schedule_id",
    "required_tool_id",
    "machine_id",
    "product_id",
    "material_id",
)

FORBIDDEN_TARGET_COLUMNS: Tuple[str, ...] = (
    "processing_time",
    "cost",
    "energy_kwh",
    "quality_label",
)

NUMERIC_FEATURES: Tuple[str, ...] = (
    "quantity",
    "operation_complexity",
    "setup_time",
    "batch_size",
    "machine_speed_factor",
    "machine_hourly_cost",
    "machine_power_kw",
    "machine_workload",
    "machine_reliability",
    "machine_availability",
    "machine_age",
    "product_complexity",
    "product_weight_kg",
    "material_hardness",
    "material_density",
    "tool_condition",
    "tool_remaining_life",
    "compatibility_score",
    "capability_level",
)

CATEGORICAL_FEATURES: Tuple[str, ...] = (
    "process_id",
    "process_category",
    "machine_type",
    "material_type",
    "shift",
)

ALL_DECISION_TIME_FEATURES: Tuple[str, ...] = NUMERIC_FEATURES + CATEGORICAL_FEATURES

TARGET_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "processing_time": {
        "task_type": "regression",
        "unit": "minutes",
        "description": "Actual duration of a manufacturing operation from start to completion.",
        "min_valid": 0.0,
    },
    "cost": {
        "task_type": "regression",
        "unit": "INR",
        "description": "Actual simulated manufacturing cost including machine run rate, tool wear, and consumables.",
        "min_valid": 0.0,
    },
    "energy_kwh": {
        "task_type": "regression",
        "unit": "kWh",
        "description": "Actual simulated electrical energy consumed during setup and active machining.",
        "min_valid": 0.0,
    },
    "quality_label": {
        "task_type": "classification",
        "unit": "binary_class",
        "encoding": {"0": "Acceptable quality", "1": "Quality issue / defect"},
        "description": "Binary quality outcome observed after executing the operation.",
    },
}


@dataclass(frozen=True)
class MLConfig:
    """Reproducible configuration for Phase 9 ML training and evaluation."""

    dataset_version: str = "v1"
    processed_dir: Path = Path("data/processed/v1")
    schema_dir: Path = Path("data/schemas")
    artifacts_dir: Path = Path("artifacts/ml_models")
    reports_dir: Path = Path("artifacts/ml_reports")
    random_seed: int = 42
    n_estimators: int = 40
    rf_max_depth: int = 6
    rf_min_samples_leaf: int = 2
    ridge_alpha: float = 1.0
    logistic_lr: float = 0.1
    logistic_epochs: int = 600
    logistic_l2: float = 0.05

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        for key in ("processed_dir", "schema_dir", "artifacts_dir", "reports_dir"):
            data[key] = str(data[key])
        return data
