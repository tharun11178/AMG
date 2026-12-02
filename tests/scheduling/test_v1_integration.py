"""Integration tests for Phase 7 baseline scheduling on cleaned V1 factory data."""

import csv
import json
from pathlib import Path

from src.scheduling.scheduling_config import SchedulingConfig
from src.scheduling.scheduling_engine import run_baseline_comparison, run_single_schedule


def test_v1_all_four_algorithms_feasible_and_schema_compliant(tmp_path: Path) -> None:
    out_dir = tmp_path / "schedules_v1"
    rep_dir = tmp_path / "reports_scheduling"

    runs, exported = run_baseline_comparison(
        dataset_version="v1",
        machine_strategy="earliest_completion_time",
        output_dir=out_dir,
        report_dir=rep_dir,
        generate_gantt=True,
    )

    assert len(runs) == 4
    algos = [r["metrics"].algorithm for r in runs]
    assert algos == ["FCFS", "SPT", "EDD", "PRIORITY"]

    for run in runs:
        assert run["validation_report"].is_feasible is True
        assert run["metrics"].feasibility is True
        assert len(run["built_schedule"].operations) == 25
        assert run["gantt"]["rendered"] is True
        assert Path(run["gantt"]["path"]).exists()

    # Check exported CSV schemas match Phase 3 JSON Schemas
    sched_schema = json.loads(Path("data/schemas/schedules_schema.json").read_text(encoding="utf-8"))
    sched_op_schema = json.loads(Path("data/schemas/schedule_operations_schema.json").read_text(encoding="utf-8"))

    with exported["schedules"].open("r", encoding="utf-8") as handle:
        sched_rows = list(csv.DictReader(handle))
        assert len(sched_rows) == 4
        assert list(sched_rows[0].keys()) == list(sched_schema["properties"].keys())

    with exported["schedule_operations"].open("r", encoding="utf-8") as handle:
        op_rows = list(csv.DictReader(handle))
        assert len(op_rows) == 100  # 4 schedules * 25 operations
        assert list(op_rows[0].keys()) == list(sched_op_schema["properties"].keys())

    assert exported["algorithm_comparison"].exists()
    assert exported["scheduling_summary_md"].exists()


def test_v1_reproducibility_and_alternate_machine_strategy(tmp_path: Path) -> None:
    cfg_a = SchedulingConfig(
        dataset_version="v1",
        algorithm="EDD",
        machine_strategy="earliest_completion_time",
        schedule_id="SCH010",
        report_dir=tmp_path / "rep1",
        generate_gantt=False,
    )
    cfg_b = SchedulingConfig(
        dataset_version="v1",
        algorithm="EDD",
        machine_strategy="earliest_completion_time",
        schedule_id="SCH010",
        report_dir=tmp_path / "rep2",
        generate_gantt=False,
    )
    run_a = run_single_schedule(cfg_a)
    run_b = run_single_schedule(cfg_b)

    assert [op.to_schema_dict() for op in run_a["built_schedule"].operations] == [
        op.to_schema_dict() for op in run_b["built_schedule"].operations
    ]

    # Alternate machine strategy (earliest_available_machine) also yields feasible schedule
    cfg_eam = SchedulingConfig(
        dataset_version="v1",
        algorithm="FCFS",
        machine_strategy="earliest_available_machine",
        schedule_id="SCH011",
        report_dir=tmp_path / "rep3",
        generate_gantt=False,
    )
    run_eam = run_single_schedule(cfg_eam)
    assert run_eam["validation_report"].is_feasible is True
