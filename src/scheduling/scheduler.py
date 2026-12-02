"""Public scheduler interface and CLI entry point for AMG-DM Phase 7."""

import argparse
from pathlib import Path

from src.scheduling.scheduling_engine import run_baseline_comparison, run_single_schedule
from src.scheduling.scheduling_config import SchedulingConfig

__all__ = ["SchedulingConfig", "run_single_schedule", "run_baseline_comparison"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AMG-DM Phase 7 Baseline FJSP Scheduling Engine.")
    parser.add_argument("--version", default="v1", help="Cleaned dataset version under data/processed/.")
    parser.add_argument(
        "--strategy",
        default="earliest_completion_time",
        choices=["earliest_completion_time", "earliest_available_machine"],
        help="Machine assignment strategy.",
    )
    parser.add_argument("--no-gantt", action="store_true", help="Disable Gantt chart generation.")
    args = parser.parse_args()

    runs, exported = run_baseline_comparison(
        dataset_version=args.version,
        machine_strategy=args.strategy,
        generate_gantt=not args.no_gantt,
    )
    print(f"Completed Phase 7 baseline comparison for '{args.version}' ({args.strategy}):")
    for run in runs:
        m = run["metrics"]
        print(
            f"  {m.schedule_id} [{m.algorithm:8s}] feasible={m.feasibility} | "
            f"makespan={m.makespan} min | tardiness={m.total_tardiness} min | "
            f"on_time={m.on_time_orders}/{m.on_time_orders + m.tardy_orders} | "
            f"util={m.machine_utilization_pct}% | cost=INR {m.total_cost} | energy={m.total_energy} kWh | "
            f"fallbacks={m.fallback_count}"
        )
    print(f"Exported files: { {k: str(v) for k, v in exported.items()} }")


if __name__ == "__main__":
    main()
