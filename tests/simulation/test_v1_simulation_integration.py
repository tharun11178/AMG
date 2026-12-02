"""Integration tests executing Phase 7 V1 schedules in the Phase 8 factory simulator."""

import csv
import json
from pathlib import Path

from src.simulation.simulation_engine import run_all_phase7_simulations


def test_v1_all_schedules_execute_accurately_and_reproducibly(tmp_path: Path) -> None:
    out_dir = tmp_path / "sim_v1"
    rep_dir = tmp_path / "rep_sim"
    art_dir = tmp_path / "art_sim"

    runs_a, export_a = run_all_phase7_simulations(
        dataset_version="v1",
        random_seed=42,
        output_dir=out_dir,
        report_dir=rep_dir,
        artifact_dir=art_dir,
        render_visuals=True,
    )
    runs_b, _ = run_all_phase7_simulations(
        dataset_version="v1",
        random_seed=42,
        output_dir=tmp_path / "sim_v1_b",
        report_dir=tmp_path / "rep_sim_b",
        artifact_dir=tmp_path / "art_sim_b",
        render_visuals=False,
    )

    assert len(runs_a) == 4
    # Compare against Phase 7 schedules.csv expectations
    with Path("data/processed/schedules/v1/schedules.csv").open("r", encoding="utf-8") as handle:
        p7_scheds = {r["schedule_id"]: r for r in csv.DictReader(handle)}

    for r_a, r_b in zip(runs_a, runs_b):
        m = r_a["metrics"]
        assert m.operations_executed == 25
        assert m.orders_completed == 5
        assert m.mean_start_deviation == 0.0
        assert m.mean_completion_deviation == 0.0
        assert m.makespan == float(p7_scheds[m.schedule_id]["makespan"])
        assert m.total_tardiness == float(p7_scheds[m.schedule_id]["total_tardiness"])

        # Busy + idle == makespan on every machine
        for m_id in m.per_machine_busy_time:
            assert round(m.per_machine_busy_time[m_id] + m.per_machine_idle_time[m_id], 2) == m.makespan

        # Deterministic reproducibility
        assert r_a["execution_records"] == r_b["execution_records"]

    # Check simulation_runs.csv matches Phase 3 JSON Schema
    sim_schema = json.loads(Path("data/schemas/simulation_runs_schema.json").read_text(encoding="utf-8"))
    with (out_dir / "simulation_runs.csv").open("r", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
        assert len(rows) == 4
        assert list(rows[0].keys()) == list(sim_schema["properties"].keys())

    # Check generated artifacts
    assert Path(export_a["visualizations"]["execution_timeline"]).exists()
    assert Path(export_a["visualizations"]["utilization_comparison"]).exists()
    assert Path(export_a["visualizations"]["order_progress"]).exists()
    assert (rep_dir / "simulation_summary.md").exists()
