"""Unified processing-time estimator (Phase 10 ML -> Phase 7 -> fallback) and ScheduleEvaluator."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from src.manufacturing_genome.graph_builder import build_graph_from_datasets
from src.manufacturing_genome.graph_export import reload_graph_from_json
from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.ml.prediction.prediction_service import PredictionService
from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.scheduling.metrics import ScheduleMetrics, compute_schedule_metrics
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.processing_time_estimator import DurationEstimate, ProcessingTimeEstimator
from src.scheduling.schedule_builder import BuiltSchedule, extract_compatibility_from_graph
from src.scheduling.schedule_validator import ScheduleValidationReport, validate_schedule


class UnifiedDurationEstimator:
    """Provides deterministic O(1) duration lookups with explicit Phase 10 ML -> Phase 7 -> fallback provenance."""

    def __init__(
        self,
        source_mode: str,
        precomputed: Dict[Tuple[str, str], DurationEstimate],
        active_source_summary: str,
        ml_available: bool,
    ) -> None:
        self.source_mode = source_mode
        self._precomputed = precomputed
        self.active_source_summary = active_source_summary
        self.ml_available = ml_available

    def estimate(self, operation_id: str, machine_id: str) -> DurationEstimate:
        key = (operation_id, machine_id)
        if key not in self._precomputed:
            raise KeyError(f"No duration estimate precomputed for ({operation_id}, {machine_id}).")
        return self._precomputed[key]


def _build_ml_feature_dict(
    op: Dict[str, Any],
    order: Dict[str, Any],
    prod: Dict[str, Any],
    mat: Dict[str, Any],
    proc: Dict[str, Any],
    tool: Optional[Dict[str, Any]],
    machine: Dict[str, Any],
    compat_row: Dict[str, Any],
    shift: str,
    default_workload: float,
) -> Dict[str, Any]:
    return {
        "quantity": int(op["quantity"]),
        "operation_complexity": int(op["operation_complexity"]),
        "setup_time": float(op["setup_time"]),
        "batch_size": int(op["batch_size"]),
        "machine_speed_factor": float(machine["speed_factor"]),
        "machine_hourly_cost": float(machine["hourly_cost"]),
        "machine_power_kw": float(machine["power_kw"]),
        "machine_workload": float(default_workload),
        "machine_reliability": float(machine["reliability"]),
        "machine_availability": float(machine["availability"]),
        "machine_age": int(machine["machine_age"]),
        "product_complexity": int(prod["complexity"]),
        "product_weight_kg": float(prod["weight_kg"]),
        "material_hardness": float(mat["hardness"]),
        "material_density": float(mat["density"]),
        "tool_condition": float(tool["condition_score"]) if tool else 0.85,
        "tool_remaining_life": float(tool["remaining_life"]) if tool else 100.0,
        "compatibility_score": float(compat_row.get("compatibility_score", 0.85)),
        "capability_level": int(compat_row.get("capability_level", 2)),
        "process_id": str(op["process_id"]),
        "process_category": str(proc["process_category"]),
        "machine_type": str(machine["machine_type"]),
        "material_type": str(mat["material_type"]),
        "shift": shift,
    }


def load_optimization_context(config: GAConfig) -> Dict[str, Any]:
    """Load factory datasets, Genome DAG, and unified processing-time estimator once per experiment."""
    datasets = load_cleaned_datasets(
        processed_dir=config.resolved_processed_dir,
        schema_dir=config.schema_dir,
    )
    if config.graph_json_path.exists():
        graph = reload_graph_from_json(config.graph_json_path)
    else:
        graph = build_graph_from_datasets(datasets)

    machines = {str(r["machine_id"]): r for r in datasets["machines"]}
    materials = {str(r["material_id"]): r for r in datasets["materials"]}
    products = {str(r["product_id"]): r for r in datasets["products"]}
    processes = {str(r["process_id"]): r for r in datasets["processes"]}
    tools = {str(r["tool_id"]): r for r in datasets["tools"]}
    orders = {str(r["order_id"]): r for r in datasets["orders"]}
    operations = {str(r["operation_id"]): r for r in datasets["operations"]}
    compat_rows = {(str(r["operation_id"]), str(r["machine_id"])): r for r in datasets["operation_machine_compatibility"]}

    precedence_manager = PrecedenceManager.from_genome_graph(graph)
    precedence_edges = [
        (str(r["predecessor_operation_id"]), str(r["successor_operation_id"]))
        for r in datasets["operation_precedence"]
    ]
    compat_with_scores = extract_compatibility_from_graph(graph)
    compat_machine_sets: Dict[str, Set[str]] = {
        op_id: {m for m, _ in mlist} for op_id, mlist in compat_with_scores.items()
    }

    p7_estimator = ProcessingTimeEstimator(
        observations=datasets["observations"],
        operations=operations,
        orders=orders,
        products=products,
        materials=materials,
        machines=machines,
    )

    ml_service: Optional[PredictionService] = None
    ml_available = False
    if config.processing_time_source == "ml_selected":
        try:
            ml_service = PredictionService.from_selected(config.selected_ml_dir)
            ml_available = True
        except Exception:
            ml_service = None
            ml_available = False

    precomputed: Dict[Tuple[str, str], DurationEstimate] = {}
    used_sources: Set[str] = set()

    for op_id, m_list in sorted(compat_with_scores.items()):
        op = operations[op_id]
        order = orders[str(op["order_id"])]
        prod = products[str(order["product_id"])]
        mat = materials[str(prod["material_id"])]
        proc = processes[str(op["process_id"])]
        tool = tools.get(str(op["required_tool_id"])) if op.get("required_tool_id") else None

        for m_id, _ in m_list:
            if config.processing_time_source == "ml_selected" and ml_service is not None:
                feats = _build_ml_feature_dict(
                    op=op,
                    order=order,
                    prod=prod,
                    mat=mat,
                    proc=proc,
                    tool=tool,
                    machine=machines[m_id],
                    compat_row=compat_rows.get((op_id, m_id), {}),
                    shift=config.shift,
                    default_workload=config.default_workload,
                )
                pred = ml_service.predict_processing_time(feats)[0]
                est = DurationEstimate(
                    operation_id=op_id,
                    machine_id=m_id,
                    processing_time=round(float(pred["predicted_processing_time_min"]), 2),
                    estimation_source=f"ml_selected_{pred['model_name']}",
                    fallback_used=False,
                    sample_count=1,
                )
            elif config.processing_time_source in ("phase7_estimator", "ml_selected"):
                est = p7_estimator.estimate(op_id, m_id)
            else:
                # Explicit deterministic fallback mode (skip observation tables intentionally)
                fallback_only = ProcessingTimeEstimator(
                    observations=[],
                    operations=operations,
                    orders=orders,
                    products=products,
                    materials=materials,
                    machines=machines,
                )
                est = fallback_only.estimate(op_id, m_id)

            precomputed[(op_id, m_id)] = est
            used_sources.add(est.estimation_source)

    summary = ",".join(sorted(used_sources))
    unified_estimator = UnifiedDurationEstimator(
        source_mode=config.processing_time_source,
        precomputed=precomputed,
        active_source_summary=summary,
        ml_available=ml_available,
    )

    return {
        "machines": machines,
        "orders": orders,
        "operations": operations,
        "precedence_manager": precedence_manager,
        "precedence_edges": precedence_edges,
        "compat_with_scores": compat_with_scores,
        "compat_machine_sets": compat_machine_sets,
        "estimator": unified_estimator,
    }


def evaluate_built_schedule(
    built: BuiltSchedule,
    ctx: Dict[str, Any],
) -> Tuple[ScheduleValidationReport, ScheduleMetrics]:
    """Validate any decoded/constructed schedule independently and compute Phase 7/11 KPIs."""
    val_report = validate_schedule(
        schedule_id=built.schedule_id,
        algorithm=built.algorithm,
        scheduled_operations=built.operations,
        machines=ctx["machines"],
        orders=ctx["orders"],
        operations=ctx["operations"],
        precedence_edges=ctx["precedence_edges"],
        compatibility_map=ctx["compat_machine_sets"],
    )
    metrics = compute_schedule_metrics(
        built=built,
        validation_report=val_report,
        machines=ctx["machines"],
        orders=ctx["orders"],
    )
    return val_report, metrics
