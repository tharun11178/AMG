"""High-level orchestration for single-run scheduling and multi-algorithm comparison."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.manufacturing_genome.graph_builder import build_graph_from_datasets
from src.manufacturing_genome.graph_export import reload_graph_from_json
from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.scheduling.gantt_visualization import render_gantt_chart
from src.scheduling.metrics import compute_schedule_metrics
from src.scheduling.precedence_manager import PrecedenceManager
from src.scheduling.processing_time_estimator import ProcessingTimeEstimator
from src.scheduling.schedule_builder import build_schedule, extract_compatibility_from_graph
from src.scheduling.schedule_exporter import export_scheduling_results
from src.scheduling.schedule_validator import validate_schedule
from src.scheduling.scheduling_config import SUPPORTED_ALGORITHMS, SchedulingConfig


def _load_scheduling_context(
    config: SchedulingConfig,
) -> Dict[str, Any]:
    """Load cleaned datasets and Manufacturing Genome graph once for fair algorithm runs."""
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
    orders = {str(r["order_id"]): r for r in datasets["orders"]}
    operations = {str(r["operation_id"]): r for r in datasets["operations"]}
    observations = datasets["observations"]

    precedence_manager = PrecedenceManager.from_genome_graph(graph)
    precedence_edges = [
        (str(r["predecessor_operation_id"]), str(r["successor_operation_id"]))
        for r in datasets["operation_precedence"]
    ]
    compat_with_scores = extract_compatibility_from_graph(graph)
    compat_machine_sets = {op_id: {m for m, _ in mlist} for op_id, mlist in compat_with_scores.items()}

    estimator = ProcessingTimeEstimator(
        observations=observations,
        operations=operations,
        orders=orders,
        products=products,
        materials=materials,
        machines=machines,
    )

    return {
        "machines": machines,
        "orders": orders,
        "operations": operations,
        "precedence_manager": precedence_manager,
        "precedence_edges": precedence_edges,
        "compat_with_scores": compat_with_scores,
        "compat_machine_sets": compat_machine_sets,
        "estimator": estimator,
    }


def run_single_schedule(
    config: SchedulingConfig,
    context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Execute one scheduling heuristic, validate independently, and compute KPIs."""
    ctx = context if context is not None else _load_scheduling_context(config)

    built = build_schedule(
        schedule_id=config.schedule_id,
        scenario_id=config.scenario_id,
        algorithm=config.algorithm,
        machine_strategy=config.machine_strategy,
        schedule_version=config.schedule_version,
        machines=ctx["machines"],
        orders=ctx["orders"],
        operations=ctx["operations"],
        precedence_manager=ctx["precedence_manager"],
        compatibility_map=ctx["compat_with_scores"],
        estimator=ctx["estimator"],
    )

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

    gantt_info = None
    if config.generate_gantt:
        gantt_info = render_gantt_chart(
            built=built,
            metrics=metrics,
            machines=ctx["machines"],
            output_path=config.report_dir / f"gantt_{built.algorithm}.png",
        )

    return {
        "built_schedule": built,
        "validation_report": val_report,
        "metrics": metrics,
        "gantt": gantt_info,
    }


def run_baseline_comparison(
    dataset_version: str = "v1",
    machine_strategy: str = "earliest_completion_time",
    scenario_id: str = "SC001",
    processed_dir: Optional[Path] = None,
    graph_json_path: Path = Path("artifacts/manufacturing_graph/graph.json"),
    schema_dir: Path = Path("data/schemas"),
    output_dir: Optional[Path] = None,
    report_dir: Path = Path("data/reports/scheduling"),
    generate_gantt: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Path]]:
    """Run FCFS, SPT, EDD, and PRIORITY on identical data, validate, and export comparison."""
    base_cfg = SchedulingConfig(
        dataset_version=dataset_version,
        algorithm="FCFS",
        machine_strategy=machine_strategy,
        scenario_id=scenario_id,
        schedule_id="SCH001",
        processed_dir=processed_dir,
        graph_json_path=graph_json_path,
        schema_dir=schema_dir,
        output_dir=output_dir,
        report_dir=report_dir,
        generate_gantt=generate_gantt,
    )
    ctx = _load_scheduling_context(base_cfg)

    runs: List[Dict[str, Any]] = []
    for idx, algo in enumerate(SUPPORTED_ALGORITHMS, start=1):
        cfg = SchedulingConfig(
            dataset_version=dataset_version,
            algorithm=algo,
            machine_strategy=machine_strategy,
            scenario_id=scenario_id,
            schedule_id=f"SCH{idx:03d}",
            schedule_version=idx,
            processed_dir=processed_dir,
            graph_json_path=graph_json_path,
            schema_dir=schema_dir,
            output_dir=output_dir,
            report_dir=report_dir,
            generate_gantt=generate_gantt,
        )
        runs.append(run_single_schedule(cfg, context=ctx))

    exported = export_scheduling_results(
        runs=runs,
        output_dir=base_cfg.resolved_output_dir,
        report_dir=report_dir,
    )
    return runs, exported
