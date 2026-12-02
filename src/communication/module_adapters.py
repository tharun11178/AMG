"""Non-invasive module adapters wrapping existing Phases 4-15 functions without altering core logic."""

from pathlib import Path
from typing import Any, Dict, List

from src.communication.config import CommunicationConfig
from src.communication.service_registry import ModuleServiceRegistry
from src.dashboard.services.disruption_service import run_live_disruption_simulation
from src.dashboard.services.experiment_service import get_research_experiments_overview
from src.dashboard.services.factory_service import get_factory_overview
from src.dashboard.services.graph_service import get_genome_overview, inspect_genome_node
from src.dashboard.services.ml_service import predict_operation_outcomes
from src.dashboard.services.optimization_service import get_nsga2_analysis
from src.dashboard.services.report_service import export_report_bytes
from src.data_generation.config import get_preset_config
from src.data_generation.generator import generate_all_datasets
from src.data_validation.loader import load_datasets
from src.data_validation.pipeline import PipelineConfig, run_validation_and_cleaning_pipeline
from src.disruptions.disruption_config import DisruptionConfig
from src.disruptions.disruption_engine import simulate_normal_vs_disrupted
from src.disruptions.disruption_generator import build_manual_disruptions
from src.disruptions.disruption_scheduler import load_schedule_for_disruption
from src.manufacturing_genome.graph_builder import build_graph_from_datasets
from src.manufacturing_genome.graph_export import reload_graph_from_json
from src.manufacturing_genome.graph_loader import load_cleaned_datasets
from src.manufacturing_genome.graph_validator import validate_manufacturing_graph
from src.optimization.genetic_algorithm.ga_config import GAConfig
from src.optimization.genetic_algorithm.ga_engine import GeneticAlgorithmEngine
from src.optimization.nsga2.nsga2_config import NSGA2Config
from src.optimization.nsga2.nsga2_engine import NSGA2Engine
from src.optimization.schedule_evaluator import load_optimization_context
from src.rescheduling.graph_impact_analyzer import analyze_graph_disruption_impact
from src.rescheduling.rescheduling_config import ReschedulingConfig
from src.rescheduling.rescheduling_engine import (
    load_baseline_schedule,
    load_rescheduling_context,
    run_rescheduling_comparison,
)
from src.scheduling.metrics import compute_schedule_metrics
from src.scheduling.schedule_builder import BuiltSchedule, ScheduledOperation, build_schedule
from src.scheduling.schedule_validator import validate_schedule
from src.scheduling.scheduling_engine import run_single_schedule
from src.scheduling.scheduling_config import SchedulingConfig
from src.simulation.simulation_engine import simulate_schedule


class _DictDurationLookup:
    """Thin adapter letting build_schedule read pre-predicted (op_id, machine_id) durations cleanly."""

    def __init__(self, durations: Dict[tuple, float], source_tag: str) -> None:
        self._durations = durations
        self._source_tag = source_tag

    def estimate(self, operation_id: str, machine_id: str) -> Any:
        from src.scheduling.processing_time_estimator import DurationEstimate

        val = self._durations.get((operation_id, machine_id))
        if val is None:
            return DurationEstimate(operation_id, machine_id, 30.0, "deterministic_fallback", True, 0)
        return DurationEstimate(operation_id, machine_id, float(val), self._source_tag, False, 1)


def register_all_amgdm_modules(
    registry: ModuleServiceRegistry,
    config: CommunicationConfig,
) -> None:
    """Register all 15 AMG-DM functional modules into ModuleServiceRegistry cleanly."""

    def _data_ingestion(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if action == "load_raw":
            in_dir = Path(payload.get("input_dir", config.synthetic_v1_dir))
            raw, schemas, meta = load_datasets(input_dir=in_dir, schema_dir=config.schema_dir)
            return {
                "table_names": sorted(raw.keys()),
                "row_counts": {k: len(v) for k, v in raw.items()},
                "metadata": meta,
            }
        if action == "load_cleaned":
            proc_dir = Path(payload.get("processed_dir", config.processed_v1_dir))
            ds = load_cleaned_datasets(processed_dir=proc_dir, schema_dir=config.schema_dir)
            return {"table_names": sorted(ds.keys()), "row_counts": {k: len(v) for k, v in ds.items()}}
        if action == "generate_preview":
            preset = str(payload.get("preset", "v1"))
            gen_cfg = get_preset_config(preset)
            ds = generate_all_datasets(gen_cfg)
            return {"preset": preset, "row_counts": {k: len(v) for k, v in ds.items()}}
        raise ValueError(f"Unsupported data_ingestion action {action!r}")

    registry.register_module(
        module_name="data_ingestion",
        responsibility="Load raw/cleaned datasets or preview deterministic synthetic datasets (Phase 4/5)",
        phase="Phase 4-5",
        handler=_data_ingestion,
        supported_actions=["load_raw", "load_cleaned", "generate_preview"],
    )

    def _data_validation(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        version = str(payload.get("dataset_version", "v1"))
        in_dir = Path(payload.get("input_dir", config.synthetic_v1_dir))
        p_cfg = PipelineConfig(
            dataset_version=version,
            input_dir=in_dir,
            output_dir=Path(payload.get("output_dir", config.processed_v1_dir)),
            schema_dir=config.schema_dir,
        )
        cleaned, reports = run_validation_and_cleaning_pipeline(
            p_cfg,
            export_outputs=bool(payload.get("export_outputs", False)),
        )
        val_rep = reports["validation_report"]
        return {
            "dataset_version": version,
            "revalidation_passed": val_rep["revalidation_passed"],
            "post_cleaning": val_rep["post_cleaning"],
            "cleaned_row_counts": val_rep["cleaned_row_counts"],
            "tables_ready": sorted(cleaned.keys()),
        }

    registry.register_module(
        module_name="data_validation",
        responsibility="Run 13-stage schema, FK, range, & manufacturing logic validation pipeline (Phase 5)",
        phase="Phase 5",
        handler=_data_validation,
        supported_actions=["validate_pipeline"],
    )

    def _manufacturing_genome(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if action == "build_graph":
            proc_dir = Path(payload.get("processed_dir", config.processed_v1_dir))
            ds = load_cleaned_datasets(processed_dir=proc_dir, schema_dir=config.schema_dir)
            graph = build_graph_from_datasets(ds)
            rep = validate_manufacturing_graph(graph, source_datasets=ds)
            return {
                "is_valid": rep.is_valid,
                "nodes": graph.number_of_nodes(),
                "edges": graph.number_of_edges(),
                "errors": rep.errors,
            }
        if action == "summary":
            ov = get_genome_overview()
            if not ov["ok"]:
                raise RuntimeError(ov["error"])
            return {"stats": ov["stats"], "node_types": ov["node_types"]}
        if action == "inspect_node":
            graph = reload_graph_from_json(config.graph_json_path)
            info = inspect_genome_node(graph, str(payload["node_id"]), payload.get("relationship_filter"))
            if not info["ok"]:
                raise ValueError(info["error"])
            return info
        raise ValueError(f"Unsupported manufacturing_genome action {action!r}")

    registry.register_module(
        module_name="manufacturing_genome",
        responsibility="Build, validate, & query Phase 6 NetworkX Manufacturing Genome graph",
        phase="Phase 6",
        handler=_manufacturing_genome,
        supported_actions=["build_graph", "summary", "inspect_node"],
    )

    def _ml_prediction(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if action == "predict":
            features = payload.get("features", payload)
            out = predict_operation_outcomes(features)
            if not out["ok"]:
                raise ValueError("; ".join(out["errors"]))
            return out
        if action == "predict_schedule_matrix":
            # Compute Phase 10 ML predictions for every compatible (operation_id, machine_id) pair
            ga_cfg = GAConfig(
                processing_time_source="ml_selected",
                selected_ml_dir=config.selected_ml_dir,
                graph_json_path=config.graph_json_path,
                schema_dir=config.schema_dir,
            )
            ctx = load_optimization_context(ga_cfg)
            est = ctx["estimator"]
            matrix: Dict[str, float] = {}
            for op_id, m_list in ctx["compat_with_scores"].items():
                for m_id, _ in m_list:
                    d = est.estimate(op_id, m_id)
                    matrix[f"{op_id}::{m_id}"] = float(d.processing_time)
            return {
                "estimation_source": est.active_source_summary,
                "pair_count": len(matrix),
                "durations_by_pair": matrix,
            }
        raise ValueError(f"Unsupported ml_prediction action {action!r}")

    registry.register_module(
        module_name="ml_prediction",
        responsibility="Predict processing time, cost, & energy via Phase 10 selected models",
        phase="Phase 9-10",
        handler=_ml_prediction,
        supported_actions=["predict", "predict_schedule_matrix"],
    )

    def _scheduling(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        algo = str(payload.get("algorithm", "FCFS")).upper()
        use_fallback = bool(payload.get("use_fallback_estimator", False))
        pair_durations = payload.get("durations_by_pair")
        s_cfg = SchedulingConfig(
            algorithm=algo,
            schedule_id=str(payload.get("schedule_id", f"SCH_COMM_{algo}")),
            scenario_id=str(payload.get("scenario_id", "SC001")),
            graph_json_path=config.graph_json_path,
            schema_dir=config.schema_dir,
            generate_gantt=False,
        )
        if pair_durations and not use_fallback:
            from src.scheduling.scheduling_engine import _load_scheduling_context

            ctx = _load_scheduling_context(s_cfg)
            lookup = {
                tuple(k.split("::", 1)): float(v)
                for k, v in pair_durations.items()
                if "::" in k
            }
            built = build_schedule(
                schedule_id=s_cfg.schedule_id,
                scenario_id=s_cfg.scenario_id,
                algorithm=algo,
                machine_strategy=s_cfg.machine_strategy,
                schedule_version=s_cfg.schedule_version,
                machines=ctx["machines"],
                orders=ctx["orders"],
                operations=ctx["operations"],
                precedence_manager=ctx["precedence_manager"],
                compatibility_map=ctx["compat_with_scores"],
                estimator=_DictDurationLookup(lookup, "ml_selected_linear_regression"),
            )
            val = validate_schedule(
                schedule_id=built.schedule_id,
                algorithm=built.algorithm,
                scheduled_operations=built.operations,
                machines=ctx["machines"],
                orders=ctx["orders"],
                operations=ctx["operations"],
                precedence_edges=ctx["precedence_edges"],
                compatibility_map=ctx["compat_machine_sets"],
            )
            met = compute_schedule_metrics(built, val, ctx["machines"], ctx["orders"])
            return {
                "schedule_id": built.schedule_id,
                "algorithm": algo,
                "estimation_source": "ml_selected_linear_regression",
                "fallback_used": False,
                "is_feasible": val.is_feasible,
                "makespan": float(met.makespan),
                "total_tardiness": float(met.total_tardiness),
                "operations": [op.to_detailed_dict() for op in built.operations],
            }

        res = run_single_schedule(s_cfg)
        met = res["metrics"]
        built = res["built_schedule"]
        return {
            "schedule_id": built.schedule_id,
            "algorithm": algo,
            "estimation_source": "phase7_fallback_estimator",
            "fallback_used": True,
            "is_feasible": bool(res["validation_report"].is_feasible),
            "makespan": float(met.makespan),
            "total_tardiness": float(met.total_tardiness),
            "operations": [op.to_detailed_dict() for op in built.operations],
        }

    registry.register_module(
        module_name="scheduling",
        responsibility="Generate FJSP schedules using FCFS/SPT/EDD/PRIORITY heuristics & ML or fallback times",
        phase="Phase 7",
        handler=_scheduling,
        supported_actions=["generate_schedule"],
    )

    def _ga_opt(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        ga_cfg = GAConfig(
            population_size=int(payload.get("population_size", 16)),
            generations=int(payload.get("generations", 10)),
            random_seed=int(payload.get("random_seed", 42)),
            selected_ml_dir=config.selected_ml_dir,
            graph_json_path=config.graph_json_path,
            schema_dir=config.schema_dir,
        )
        engine = GeneticAlgorithmEngine(ga_cfg)
        res = engine.run(schedule_id=str(payload.get("schedule_id", "SCH_GA_COMM")))
        return {
            "algorithm": "GA",
            "schedule_id": res.best_individual.built_schedule.schedule_id,
            "makespan": float(res.best_individual.metrics.makespan),
            "total_tardiness": float(res.best_individual.metrics.total_tardiness),
            "is_feasible": bool(res.best_individual.validation_report.is_feasible),
            "generations_run": res.total_generations_run,
            "operations": [op.to_detailed_dict() for op in res.best_individual.built_schedule.operations],
        }

    registry.register_module(
        module_name="genetic_algorithm",
        responsibility="Run Phase 11 single-objective Genetic Algorithm FJSP optimizer",
        phase="Phase 11",
        handler=_ga_opt,
        supported_actions=["optimize"],
    )

    def _nsga2_opt(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if action == "pareto_summary":
            ov = get_nsga2_analysis()
            if not ov["ok"]:
                raise RuntimeError(ov["error"])
            return {"pareto_count": len(ov["solutions"]), "solutions": ov["solutions"]}
        n_cfg = NSGA2Config(
            population_size=int(payload.get("population_size", 16)),
            generations=int(payload.get("generations", 8)),
            random_seed=int(payload.get("random_seed", 42)),
            selected_ml_dir=config.selected_ml_dir,
            graph_json_path=config.graph_json_path,
            schema_dir=config.schema_dir,
        )
        res = NSGA2Engine(n_cfg).run()
        return {
            "algorithm": "NSGA-II",
            "pareto_front_size": len(res.pareto_solutions),
            "solutions": [
                {
                    "solution_id": s.solution_id,
                    "makespan": s.objectives[0],
                    "total_tardiness": s.objectives[1],
                    "total_cost": s.objectives[2],
                    "total_energy": s.objectives[3],
                }
                for s in res.pareto_solutions
            ],
        }

    registry.register_module(
        module_name="nsga2_optimization",
        responsibility="Execute/inspect Phase 12 NSGA-II 4-objective Pareto optimization",
        phase="Phase 12",
        handler=_nsga2_opt,
        supported_actions=["optimize", "pareto_summary"],
    )

    def _simulation(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        schedule_source = str(payload.get("schedule_source", "phase11_ga"))
        d_cfg = DisruptionConfig(
            schedule_source=schedule_source,
            graph_json_path=config.graph_json_path,
            processed_dir=config.processed_v1_dir,
            schema_dir=config.schema_dir,
        )
        sched_id, algo, sched_ops = load_schedule_for_disruption(d_cfg)
        ds = load_cleaned_datasets(config.processed_v1_dir, config.schema_dir)
        compat = {}
        for row in ds["operation_machine_compatibility"]:
            if row.get("compatible"):
                compat.setdefault(str(row["operation_id"]), set()).add(str(row["machine_id"]))
        sim = simulate_schedule(
            simulation_id="SIM_COMM_01",
            schedule_id=sched_id,
            scenario_id=str(payload.get("scenario_id", "SC001")),
            algorithm=algo,
            scheduled_operations=sched_ops,
            machines={str(r["machine_id"]): r for r in ds["machines"]},
            orders={str(r["order_id"]): r for r in ds["orders"]},
            operations={str(r["operation_id"]): r for r in ds["operations"]},
            precedence_edges=[(str(r["predecessor_operation_id"]), str(r["successor_operation_id"])) for r in ds["operation_precedence"]],
            compatibility_sets=compat,
        )
        m = sim["metrics"]
        return {
            "schedule_id": sched_id,
            "makespan": float(m.makespan),
            "operations_executed": len(sim["execution_records"]),
            "total_tardiness": float(m.total_tardiness),
        }

    registry.register_module(
        module_name="factory_simulation",
        responsibility="Run Phase 8 discrete-event factory simulation on validated schedules",
        phase="Phase 8",
        handler=_simulation,
        supported_actions=["simulate"],
    )

    def _disruption(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if action == "build_disruptions":
            ds = load_cleaned_datasets(config.processed_v1_dir, config.schema_dir)
            specs = payload.get("specs") or [
                {"event_id": "E101", "event_type": "MACHINE_BREAKDOWN", "machine_id": "M01", "start_time": 125.0, "duration": 45.0, "severity": "HIGH"}
            ]
            evs = build_manual_disruptions(
                specs,
                valid_machines={str(m["machine_id"]) for m in ds["machines"]},
                valid_operations={str(o["operation_id"]) for o in ds["operations"]},
                scenario_id=str(payload.get("scenario_id", "SC001")),
            )
            return {"event_count": len(evs), "events": [e.to_dict() for e in evs]}
        out = run_live_disruption_simulation(
            schedule_source=str(payload.get("schedule_source", "phase11_ga")),
            event_type=str(payload.get("event_type", "MACHINE_BREAKDOWN")),
            machine_id=str(payload.get("machine_id", "M01")),
            operation_id=str(payload.get("operation_id", "O005-01")),
            start_time=float(payload.get("start_time", 125.0)),
            duration=float(payload.get("duration", 45.0)),
            severity=str(payload.get("severity", "HIGH")),
            interruption_policy=str(payload.get("interruption_policy", "PREEMPTIVE_RESUME")),
            random_seed=int(payload.get("random_seed", 42)),
            mode=str(payload.get("mode", "manual")),
        )
        if not out["ok"]:
            raise ValueError("; ".join(out["errors"]))
        return {
            "schedule_id": out["schedule_id"],
            "events": out["events"],
            "impact_metrics": out["impact_metrics"],
        }

    registry.register_module(
        module_name="disruption_detection",
        responsibility="Generate/detect Phase 13 breakdowns, maintenance, and processing delays",
        phase="Phase 13",
        handler=_disruption,
        supported_actions=["build_disruptions", "simulate_disruption"],
    )

    def _impact(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        r_cfg = ReschedulingConfig(
            schedule_source=str(payload.get("schedule_source", "phase11_ga")),
            graph_json_path=config.graph_json_path,
            selected_ml_dir=config.selected_ml_dir,
            schema_dir=config.schema_dir,
        )
        ctx = load_rescheduling_context(r_cfg)
        _, _, base_ops = load_baseline_schedule(r_cfg)
        specs = payload.get("specs") or [
            {"event_id": "E101", "event_type": "MACHINE_BREAKDOWN", "machine_id": "M01", "start_time": 125.0, "duration": 45.0, "severity": "HIGH"}
        ]
        evs = build_manual_disruptions(specs, set(ctx["machines"]), set(ctx["operations"]), r_cfg.scenario_id)
        t_res = float(payload.get("rescheduling_time", min(e.event_start_time for e in evs)))
        rep = analyze_graph_disruption_impact(
            graph=ctx["graph"],
            baseline_ops=base_ops,
            events=evs,
            rescheduling_time=t_res,
            interruption_policy=str(payload.get("interruption_policy", "PREEMPTIVE_RESUME")),
        )
        return {
            "rescheduling_time": rep.rescheduling_time,
            "directly_affected_ops": sorted(rep.directly_affected_ops),
            "precedence_dependent_ops": sorted(rep.precedence_dependent_ops),
            "total_impacted_ops": len(rep.impacted_ops),
            "unaffected_ops": sorted(rep.unaffected_ops),
        }

    registry.register_module(
        module_name="impact_analysis",
        responsibility="Traverse Manufacturing Genome to quantify direct & downstream disruption impact",
        phase="Phase 13-14",
        handler=_impact,
        supported_actions=["analyze_impact"],
    )

    def _resched(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        r_cfg = ReschedulingConfig(
            experiment_id=str(payload.get("experiment_id", "COMM_RESCHED")),
            schedule_source=str(payload.get("schedule_source", "phase11_ga")),
            interruption_policy=str(payload.get("interruption_policy", "PREEMPTIVE_RESUME")),
            population_size=int(payload.get("population_size", 14)),
            generations=int(payload.get("generations", 10)),
            random_seed=int(payload.get("random_seed", 42)),
            graph_json_path=config.graph_json_path,
            selected_ml_dir=config.selected_ml_dir,
            schema_dir=config.schema_dir,
        )
        ctx = load_rescheduling_context(r_cfg)
        sid, algo, base_ops = load_baseline_schedule(r_cfg)
        specs = payload.get("specs") or [
            {"event_id": "E101", "event_type": "MACHINE_BREAKDOWN", "machine_id": "M01", "start_time": 125.0, "duration": 45.0, "severity": "HIGH"}
        ]
        evs = build_manual_disruptions(specs, set(ctx["machines"]), set(ctx["operations"]), r_cfg.scenario_id)
        out = run_rescheduling_comparison(r_cfg, evs, ctx=ctx, baseline_schedule=(sid, algo, base_ops))
        return {
            "comparison_summary": out["comparison_summary"].to_dict(),
            "selective_feasible": out["selective_result"].validation.is_feasible,
            "full_feasible": out["full_result"].validation.is_feasible,
            "selective_operations": [op.to_detailed_dict() for op in out["selective_result"].schedule.operations],
            "explanation_count": len(out["explanations"]),
        }

    registry.register_module(
        module_name="intelligent_rescheduling",
        responsibility="Execute Phase 14 Graph-Guided Selective Repair & Full Rescheduling Baseline",
        phase="Phase 14",
        handler=_resched,
        supported_actions=["compare"],
    )

    def _validator(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        raw_ops = payload.get("operations", [])
        if not raw_ops:
            raise ValueError("schedule_validation.validate requires non-empty 'operations' list.")
        sched_ops = [ScheduledOperation(**row) if isinstance(row, dict) else row for row in raw_ops]
        r_cfg = ReschedulingConfig(graph_json_path=config.graph_json_path, selected_ml_dir=config.selected_ml_dir, schema_dir=config.schema_dir)
        ctx = load_optimization_context(
            GAConfig(processing_time_source="phase7_estimator", graph_json_path=config.graph_json_path, schema_dir=config.schema_dir)
        )
        rep = validate_schedule(
            schedule_id=str(payload.get("schedule_id", sched_ops[0].schedule_id)),
            algorithm=str(payload.get("algorithm", sched_ops[0].scheduling_algorithm)),
            scheduled_operations=sched_ops,
            machines=ctx["machines"],
            orders=ctx["orders"],
            operations=ctx["operations"],
            precedence_edges=ctx["precedence_edges"],
            compatibility_map=ctx["compat_machine_sets"],
        )
        return {"is_feasible": rep.is_feasible, "errors": rep.errors, "warnings": rep.warnings, "info": rep.info}

    registry.register_module(
        module_name="schedule_validation",
        responsibility="Independently verify completeness, compatibility, precedence, release, & machine capacity",
        phase="Phase 7",
        handler=_validator,
        supported_actions=["validate"],
    )

    def _experiments(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        ov = get_research_experiments_overview(
            experiment_filter=str(payload.get("experiment_filter", "ALL")),
            algo_filter=str(payload.get("algo_filter", "ALL")),
        )
        return {
            "ok": ov["ok"],
            "hypothesis": ov["hypothesis"],
            "scheduling_count": len(ov["scheduling_optimization_rows"]),
            "pairwise_count": len(ov["rescheduling_pairwise"]),
        }

    registry.register_module(
        module_name="experiment_analysis",
        responsibility="Aggregate cross-phase KPIs & evaluate Central Research Hypothesis",
        phase="Phase 15",
        handler=_experiments,
        supported_actions=["evaluate"],
    )

    def _reporting(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        out = export_report_bytes(
            report_key=str(payload.get("report_key", "final_research_summary")),
            fmt=str(payload.get("fmt", "md")),
            save_copy=bool(payload.get("save_copy", False)),
        )
        if not out["ok"]:
            raise ValueError(out["error"])
        return {"filename": out["filename"], "media_type": out["media_type"], "byte_length": len(out["content"])}

    registry.register_module(
        module_name="reporting",
        responsibility="Generate CSV, Markdown, HTML, & ReportLab PDF research exports",
        phase="Phase 15",
        handler=_reporting,
        supported_actions=["export"],
    )

    def _dashboard_gw(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        ov = get_factory_overview()
        return {"ok": ov["ok"], "kpis": ov.get("kpis", {})}

    registry.register_module(
        module_name="dashboard",
        responsibility="UI gateway module routing overview & user workflow queries",
        phase="Phase 15",
        handler=_dashboard_gw,
        supported_actions=["overview"],
    )
