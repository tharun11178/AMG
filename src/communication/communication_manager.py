"""Top-level CommunicationManager unifying registry, routing, validation, logging, & 5 workflows."""

from typing import Any, Dict, List, Optional

from src.communication.communication_logger import CommunicationLogger
from src.communication.config import CommunicationConfig
from src.communication.contract_validator import ContractValidator
from src.communication.event_bus import EventBus
from src.communication.event_models import CommunicationEvent
from src.communication.message_models import (
    CommunicationRequest,
    CommunicationResponse,
    ResponseStatus,
)
from src.communication.message_router import MessageRouter
from src.communication.module_adapters import register_all_amgdm_modules
from src.communication.service_registry import ModuleServiceRegistry


class CommunicationManager:
    """Central orchestrator connecting Dashboard, ML, Genome, Scheduling, Optimization, & Rescheduling."""

    def __init__(
        self,
        config: Optional[CommunicationConfig] = None,
        register_defaults: bool = True,
    ) -> None:
        self.config = config or CommunicationConfig()
        self.logger = CommunicationLogger(self.config)
        self.validator = ContractValidator(self.config)
        self.registry = ModuleServiceRegistry()
        self.event_bus = EventBus(logger=self.logger, max_history=self.config.max_event_history)
        self.router = MessageRouter(self.registry, self.validator, self.logger, self.config)
        if register_defaults:
            register_all_amgdm_modules(self.registry, self.config)

    def send_request(
        self,
        request: Any,
        timeout_seconds: Optional[float] = None,
    ) -> CommunicationResponse:
        """Send an envelope request cleanly through ContractValidator and MessageRouter."""
        return self.router.route(request, timeout_seconds=timeout_seconds)

    def publish_event(
        self,
        event_type: str,
        source_module: str,
        scenario_id: str = "SC001",
        payload: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> CommunicationEvent:
        evt = CommunicationEvent(
            event_type=event_type,
            source_module=source_module,
            scenario_id=scenario_id,
            payload=payload or {},
            metadata=metadata or {},
        )
        return self.event_bus.publish(evt)

    # ---- Workflow 1: Dataset -> Validation -> Manufacturing Genome ----
    def run_workflow_dataset_to_genome(self, dataset_version: str = "v1") -> Dict[str, Any]:
        req_ingest = CommunicationRequest(
            source_module="orchestrator",
            target_module="data_ingestion",
            action="load_raw",
        )
        r_ingest = self.send_request(req_ingest)
        if r_ingest.status != ResponseStatus.SUCCESS:
            return {"ok": False, "failed_step": "data_ingestion", "response": r_ingest}

        r_val = self.send_request(
            CommunicationRequest(
                source_module="data_ingestion",
                target_module="data_validation",
                action="validate_pipeline",
                payload={"dataset_version": dataset_version, "export_outputs": False},
            )
        )
        if r_val.status != ResponseStatus.SUCCESS or not r_val.result.get("revalidation_passed"):
            return {"ok": False, "failed_step": "data_validation", "response": r_val}

        evt_val = self.publish_event(
            "DATASET_VALIDATED",
            "data_validation",
            payload={"dataset_version": dataset_version, "post_cleaning": r_val.result.get("post_cleaning", {})},
        )

        r_graph = self.send_request(
            CommunicationRequest(
                source_module="data_validation",
                target_module="manufacturing_genome",
                action="build_graph",
            )
        )
        if r_graph.status != ResponseStatus.SUCCESS or not r_graph.result.get("is_valid"):
            return {"ok": False, "failed_step": "manufacturing_genome", "response": r_graph}

        evt_graph = self.publish_event(
            "GRAPH_CREATED",
            "manufacturing_genome",
            payload={"nodes": r_graph.result.get("nodes"), "edges": r_graph.result.get("edges")},
        )
        return {
            "ok": True,
            "responses": [r_ingest, r_val, r_graph],
            "events": [evt_val, evt_graph],
        }

    # ---- Workflow 2: ML Prediction -> Scheduling (with Fallback when ML is unavailable) ----
    def run_workflow_ml_to_scheduling(
        self,
        algorithm: str = "FCFS",
        scenario_id: str = "SC001",
    ) -> Dict[str, Any]:
        r_ml = self.send_request(
            CommunicationRequest(
                source_module="scheduling",
                target_module="ml_prediction",
                action="predict_schedule_matrix",
            )
        )
        events: List[CommunicationEvent] = []
        fallback_used = False
        durations = None

        if r_ml.status == ResponseStatus.SUCCESS:
            durations = r_ml.result.get("durations_by_pair")
            events.append(
                self.publish_event(
                    "PREDICTION_COMPLETED",
                    "ml_prediction",
                    scenario_id=scenario_id,
                    payload={"pair_count": r_ml.result.get("pair_count"), "source": r_ml.result.get("estimation_source")},
                )
            )
        else:
            fallback_used = True

        r_sched = self.send_request(
            CommunicationRequest(
                source_module="ml_prediction" if not fallback_used else "orchestrator",
                target_module="scheduling",
                action="generate_schedule",
                payload={
                    "algorithm": algorithm,
                    "scenario_id": scenario_id,
                    "use_fallback_estimator": fallback_used,
                    "durations_by_pair": durations,
                },
            )
        )
        if r_sched.status != ResponseStatus.SUCCESS:
            return {"ok": False, "failed_step": "scheduling", "ml_response": r_ml, "schedule_response": r_sched}

        if fallback_used:
            # Expose clean FALLBACK status indicating scheduling succeeded via Phase 7 deterministic estimator
            r_sched = r_sched.model_copy(
                update={
                    "status": ResponseStatus.FALLBACK,
                    "metadata": {**r_sched.metadata, "fallback_reason": r_ml.error.message if r_ml.error else "ML unavailable"},
                }
            )

        events.append(
            self.publish_event(
                "SCHEDULE_GENERATED",
                "scheduling",
                scenario_id=scenario_id,
                payload={
                    "schedule_id": r_sched.result.get("schedule_id"),
                    "algorithm": algorithm,
                    "makespan": r_sched.result.get("makespan"),
                    "fallback_used": fallback_used,
                },
            )
        )
        return {
            "ok": True,
            "fallback_used": fallback_used,
            "ml_response": r_ml,
            "schedule_response": r_sched,
            "events": events,
        }

    # ---- Workflow 3: Optimization -> Independent Validation ----
    def run_workflow_optimization(
        self,
        method: str = "GA",
        population_size: int = 12,
        generations: int = 8,
        random_seed: int = 42,
    ) -> Dict[str, Any]:
        target = "nsga2_optimization" if method.upper() == "NSGA-II" else "genetic_algorithm"
        r_opt = self.send_request(
            CommunicationRequest(
                source_module="scheduling",
                target_module=target,
                action="optimize",
                payload={"population_size": population_size, "generations": generations, "random_seed": random_seed},
            )
        )
        if r_opt.status != ResponseStatus.SUCCESS:
            return {"ok": False, "failed_step": target, "opt_response": r_opt}

        events = [
            self.publish_event(
                "OPTIMIZATION_COMPLETED",
                target,
                payload={"algorithm": r_opt.result.get("algorithm"), "makespan": r_opt.result.get("makespan")},
            )
        ]

        r_val = None
        if "operations" in r_opt.result:
            r_val = self.send_request(
                CommunicationRequest(
                    source_module=target,
                    target_module="schedule_validation",
                    action="validate",
                    payload={"operations": r_opt.result["operations"], "schedule_id": r_opt.result.get("schedule_id", "SCH_OPT")},
                )
            )
            if r_val.status == ResponseStatus.SUCCESS:
                events.append(
                    self.publish_event(
                        "SCHEDULE_VALIDATED",
                        "schedule_validation",
                        payload={"is_feasible": r_val.result.get("is_feasible"), "schedule_id": r_opt.result.get("schedule_id")},
                    )
                )
        return {"ok": True, "opt_response": r_opt, "validation_response": r_val, "events": events}

    # ---- Workflow 4: Disruption -> Impact Analysis -> Selective Rescheduling -> Validation ----
    def run_workflow_disruption_to_rescheduling(
        self,
        specs: Optional[List[Dict[str, Any]]] = None,
        interruption_policy: str = "PREEMPTIVE_RESUME",
        scenario_id: str = "SC001",
        population_size: int = 12,
        generations: int = 8,
    ) -> Dict[str, Any]:
        events: List[CommunicationEvent] = []
        ev_specs = specs or [
            {"event_id": "E101", "event_type": "MACHINE_BREAKDOWN", "machine_id": "M01", "start_time": 125.0, "duration": 45.0, "severity": "HIGH"}
        ]
        events.append(self.publish_event("SIMULATION_STARTED", "factory_simulation", scenario_id=scenario_id))

        r_disr = self.send_request(
            CommunicationRequest(
                source_module="factory_simulation",
                target_module="disruption_detection",
                action="build_disruptions",
                payload={"specs": ev_specs, "scenario_id": scenario_id},
            )
        )
        if r_disr.status != ResponseStatus.SUCCESS:
            return {"ok": False, "failed_step": "disruption_detection", "disruption_response": r_disr}

        for ev in r_disr.result.get("events", []):
            if ev.get("event_type") == "MACHINE_BREAKDOWN":
                events.append(self.publish_event("MACHINE_FAILURE_DETECTED", "disruption_detection", scenario_id=scenario_id, payload=ev))
            events.append(self.publish_event("DISRUPTION_DETECTED", "disruption_detection", scenario_id=scenario_id, payload=ev))

        r_imp = self.send_request(
            CommunicationRequest(
                source_module="disruption_detection",
                target_module="impact_analysis",
                action="analyze_impact",
                payload={"specs": ev_specs, "interruption_policy": interruption_policy},
            )
        )
        if r_imp.status != ResponseStatus.SUCCESS:
            return {"ok": False, "failed_step": "impact_analysis", "impact_response": r_imp}

        events.append(self.publish_event("IMPACT_ANALYSIS_COMPLETED", "impact_analysis", scenario_id=scenario_id, payload=r_imp.result))

        r_resch = self.send_request(
            CommunicationRequest(
                source_module="impact_analysis",
                target_module="intelligent_rescheduling",
                action="compare",
                payload={
                    "specs": ev_specs,
                    "interruption_policy": interruption_policy,
                    "population_size": population_size,
                    "generations": generations,
                },
            )
        )
        if r_resch.status != ResponseStatus.SUCCESS:
            return {"ok": False, "failed_step": "intelligent_rescheduling", "rescheduling_response": r_resch}

        r_val = self.send_request(
            CommunicationRequest(
                source_module="intelligent_rescheduling",
                target_module="schedule_validation",
                action="validate",
                payload={"operations": r_resch.result["selective_operations"], "schedule_id": "SCH_COMM_SELECTIVE"},
            )
        )
        if r_val.status == ResponseStatus.SUCCESS:
            events.append(
                self.publish_event(
                    "SCHEDULE_VALIDATED",
                    "schedule_validation",
                    scenario_id=scenario_id,
                    payload={"is_feasible": r_val.result.get("is_feasible")},
                )
            )

        events.append(
            self.publish_event(
                "RESCHEDULING_COMPLETED",
                "intelligent_rescheduling",
                scenario_id=scenario_id,
                payload=r_resch.result.get("comparison_summary", {}),
            )
        )
        events.append(self.publish_event("SIMULATION_COMPLETED", "factory_simulation", scenario_id=scenario_id))

        return {
            "ok": True,
            "disruption_response": r_disr,
            "impact_response": r_imp,
            "rescheduling_response": r_resch,
            "validation_response": r_val,
            "events": events,
        }

    # ---- Workflow 5: Dashboard -> Relevant Module ----
    def dispatch_dashboard_request(
        self,
        target_module: str,
        action: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> CommunicationResponse:
        return self.send_request(
            CommunicationRequest(
                source_module="dashboard",
                target_module=target_module,
                action=action,
                payload=payload or {},
            )
        )
