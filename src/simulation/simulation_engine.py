"""Event-driven Factory Simulation Engine executing Phase 7 schedules."""

import argparse
import csv
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.scheduling.schedule_builder import ScheduledOperation
from src.scheduling.schedule_validator import validate_schedule
from src.simulation.event_processor import EventProcessor
from src.simulation.event_queue import EventQueue
from src.simulation.execution_tracker import collect_execution_records
from src.simulation.factory_state import FactoryState
from src.simulation.machine_state import MachineState
from src.simulation.operation_state import OperationState
from src.simulation.order_state import OrderState
from src.simulation.simulation_clock import SimulationClock
from src.simulation.simulation_logger import SimulationLogger
from src.simulation.simulation_metrics import compute_simulation_metrics
from src.simulation.simulation_report import export_simulation_outputs


def simulate_schedule(
    simulation_id: str,
    schedule_id: str,
    scenario_id: str,
    algorithm: str,
    scheduled_operations: List[ScheduledOperation],
    machines: Dict[str, Dict[str, Any]],
    orders: Dict[str, Dict[str, Any]],
    operations: Dict[str, Dict[str, Any]],
    precedence_edges: List[Tuple[str, str]],
    compatibility_sets: Dict[str, Set[str]],
    random_seed: int = 42,
    data_provenance: str = "synthetic",
) -> Dict[str, Any]:
    """Validate a Phase 7 schedule and execute it chronologically via discrete events."""
    # 1-2. Validate incoming schedule before simulation begins
    val_report = validate_schedule(
        schedule_id=schedule_id,
        algorithm=algorithm,
        scheduled_operations=scheduled_operations,
        machines=machines,
        orders=orders,
        operations=operations,
        precedence_edges=precedence_edges,
        compatibility_map=compatibility_sets,
    )
    if not val_report.is_feasible:
        raise ValueError(f"Cannot simulate infeasible schedule {schedule_id}: {val_report.errors}")

    # 3-6. Initialize clock, queue, machines, operations, orders, and precedence
    clock = SimulationClock(start_time=0.0)
    queue = EventQueue()
    machine_states = {m_id: MachineState(machine_id=m_id) for m_id in sorted(machines)}

    ops_per_order: Dict[str, int] = {}
    for op in operations.values():
        oid = str(op["order_id"])
        ops_per_order[oid] = ops_per_order.get(oid, 0) + 1

    order_states = {
        o_id: OrderState(
            order_id=o_id,
            release_time=float(o["release_time"]),
            due_time=float(o["due_time"]),
            total_operations=ops_per_order.get(o_id, 0),
        )
        for o_id, o in sorted(orders.items())
    }

    op_states = {
        item.operation_id: OperationState(
            operation_id=item.operation_id,
            order_id=item.order_id,
            assigned_machine_id=item.machine_id,
            planned_start_time=float(item.start_time),
            planned_end_time=float(item.end_time),
        )
        for item in scheduled_operations
    }

    preds: Dict[str, Set[str]] = {op_id: set() for op_id in operations}
    succs: Dict[str, Set[str]] = {op_id: set() for op_id in operations}
    for p, s in precedence_edges:
        if p in preds and s in preds:
            preds[s].add(p)
            succs[p].add(s)

    state = FactoryState(
        simulation_id=simulation_id,
        schedule_id=schedule_id,
        scenario_id=scenario_id,
        clock=clock,
        event_queue=queue,
        machines=machine_states,
        operations=op_states,
        orders=order_states,
        predecessors=preds,
        successors=succs,
        simulation_status="RUNNING",
    )

    logger = SimulationLogger(simulation_id=simulation_id)
    logger.log(
        timestamp=0.0,
        event_type="SIMULATION_STARTED",
        description=f"Simulation {simulation_id} started for schedule {schedule_id} ({algorithm}).",
        state_changes="Simulation: INITIALIZED -> RUNNING",
    )

    # 7-15. Seed release events & process chronologically until queue empties
    processor = EventProcessor(state=state, logger=logger)
    processor.seed_initial_events()

    while not state.event_queue.is_empty():
        next_event = state.event_queue.pop()
        processor.process_event(next_event)

    if not state.is_all_operations_completed():
        incomplete = sorted(set(state.operations) - state.completed_operations)
        raise RuntimeError(f"Simulation ended with incomplete operations: {incomplete}")

    horizon = round(max((float(op.actual_end_time or 0.0) for op in state.operations.values()), default=0.0), 4)
    for m_state in state.machines.values():
        m_state.finalize_at(horizon)

    state.simulation_status = "COMPLETED"
    logger.log(
        timestamp=state.clock.current_time,
        event_type="SIMULATION_COMPLETED",
        description=f"Simulation {simulation_id} completed all {len(state.operations)} operations at t={horizon} min.",
        state_changes="Simulation: RUNNING -> COMPLETED",
    )

    execution_records = collect_execution_records(state)
    metrics = compute_simulation_metrics(state, algorithm=algorithm, execution_records=execution_records)

    sim_run_record = {
        "simulation_id": simulation_id,
        "scenario_id": scenario_id,
        "schedule_id": schedule_id,
        "random_seed": random_seed,
        "data_provenance": data_provenance,
        "simulation_start": 0.0,
        "simulation_end": horizon,
        "status": "COMPLETED",
    }

    return {
        "factory_state": state,
        "validation_report": val_report,
        "execution_records": execution_records,
        "metrics": metrics,
        "logs": logger.to_dicts(),
        "simulation_run_record": sim_run_record,
    }


def _load_phase7_schedules(schedules_dir: Path) -> Dict[str, Dict[str, Any]]:
    sched_headers: Dict[str, Dict[str, Any]] = {}
    with (schedules_dir / "schedules.csv").open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            sched_headers[row["schedule_id"]] = row

    ops_by_sched: Dict[str, List[ScheduledOperation]] = {sid: [] for sid in sched_headers}
    detailed_path = schedules_dir / "schedule_operations_detailed.csv"
    if detailed_path.exists():
        with detailed_path.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                sid = row["schedule_id"]
                if sid in ops_by_sched:
                    ops_by_sched[sid].append(
                        ScheduledOperation(
                            schedule_id=sid,
                            scenario_id=row["scenario_id"],
                            operation_id=row["operation_id"],
                            order_id=row["order_id"],
                            machine_id=row["machine_id"],
                            start_time=float(row["start_time"]),
                            end_time=float(row["end_time"]),
                            processing_time=float(row["processing_time"]),
                            setup_time=float(row["setup_time"]),
                            scheduling_algorithm=row["scheduling_algorithm"],
                            assignment_status=row["assignment_status"],
                            estimation_source=row["estimation_source"],
                            fallback_used=row["fallback_used"] == "True",
                        )
                    )
    return {"headers": sched_headers, "operations": ops_by_sched}


def run_all_phase7_simulations(
    dataset_version: str = "v1",
    random_seed: int = 42,
    processed_dir: Optional[Path] = None,
    schedules_dir: Optional[Path] = None,
    schema_dir: Path = Path("data/schemas"),
    output_dir: Optional[Path] = None,
    report_dir: Path = Path("data/reports/simulation"),
    artifact_dir: Path = Path("artifacts/simulation"),
    render_visuals: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Load Phase 7 schedules and execute each in the discrete-event factory simulator."""
    p_dir = processed_dir if processed_dir is not None else Path("data/processed") / dataset_version
    s_dir = schedules_dir if schedules_dir is not None else Path("data/processed/schedules") / dataset_version
    out_dir = output_dir if output_dir is not None else Path("data/processed/simulation") / dataset_version

    datasets = load_cleaned_datasets(processed_dir=p_dir, schema_dir=schema_dir)
    machines = {str(r["machine_id"]): r for r in datasets["machines"]}
    orders = {str(r["order_id"]): r for r in datasets["orders"]}
    operations = {str(r["operation_id"]): r for r in datasets["operations"]}
    precedence_edges = [
        (str(r["predecessor_operation_id"]), str(r["successor_operation_id"]))
        for r in datasets["operation_precedence"]
    ]
    compat_sets: Dict[str, Set[str]] = {}
    for row in datasets["operation_machine_compatibility"]:
        if row["compatible"] is True:
            compat_sets.setdefault(str(row["operation_id"]), set()).add(str(row["machine_id"]))

    loaded = _load_phase7_schedules(s_dir)
    runs: List[Dict[str, Any]] = []
    for idx, (sched_id, header) in enumerate(sorted(loaded["headers"].items()), start=1):
        res = simulate_schedule(
            simulation_id=f"SIM{idx:03d}",
            schedule_id=sched_id,
            scenario_id=str(header["scenario_id"]),
            algorithm=str(header["algorithm"]),
            scheduled_operations=loaded["operations"][sched_id],
            machines=machines,
            orders=orders,
            operations=operations,
            precedence_edges=precedence_edges,
            compatibility_sets=compat_sets,
            random_seed=random_seed,
        )
        runs.append(res)

    export_info = export_simulation_outputs(
        runs=runs,
        output_dir=out_dir,
        report_dir=report_dir,
        artifact_dir=artifact_dir,
        render_visuals=render_visuals,
    )
    return runs, export_info


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AMG-DM Phase 8 Factory Simulation.")
    parser.add_argument("--version", default="v1", help="Dataset version under data/processed/.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed metadata.")
    parser.add_argument("--no-visuals", action="store_true", help="Disable optional visualization generation.")
    args = parser.parse_args()

    runs, export_info = run_all_phase7_simulations(
        dataset_version=args.version,
        random_seed=args.seed,
        render_visuals=not args.no_visuals,
    )
    print(f"Completed Phase 8 simulations for '{args.version}' ({len(runs)} schedules executed):")
    for r in runs:
        m = r["metrics"]
        print(
            f"  {m.simulation_id} [{m.schedule_id}/{m.algorithm:8s}] ops={m.operations_executed} "
            f"orders={m.orders_completed} makespan={m.makespan} min tardiness={m.total_tardiness} min "
            f"util={m.average_machine_utilization_pct}% mean_wait={m.mean_waiting_time} min dev={m.mean_completion_deviation}"
        )
    print(f"Visualizations: {export_info['visualizations']}")


if __name__ == "__main__":
    main()
