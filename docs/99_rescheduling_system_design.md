# 99 — Intelligent Rescheduling System Design (Phase 14)

## 1. Purpose
Phase 14 introduces **Intelligent Rescheduling and Graph-Guided Selective Schedule Repair** to AMG-DM. Instead of discarding the entire production schedule when a shop-floor disruption hits, AMG-DM uses the Phase 6 Manufacturing Genome knowledge graph to isolate affected operations, protect unaffected work as frozen anchors, expand the repair scope strictly when hard precedence or resource conflicts arise, and repair affected operations with Phase 10 ML durations.

## 2. Core Research Question
*"Can a graph-guided selective rescheduling framework improve manufacturing recovery after disruptions while reducing unnecessary schedule changes compared with traditional full rescheduling approaches?"*

## 3. Architecture Overview (`src/rescheduling/`)
1. **Configuration & State Contracts (`rescheduling_config.py`)**: Defines `ReschedulingConfig`, interruption policies (`PREEMPTIVE_RESUME`, `NON_PREEMPTIVE`, `RESTART`), and canonical operation classification constants.
2. **Genome Traversal & Impact Analysis (`dependency_traversal.py`, `graph_impact_analyzer.py`)**: Maps disruption events (`MACHINE_BREAKDOWN`, `MACHINE_DOWNTIME`, `MAINTENANCE`, `PROCESSING_DELAY`) onto the Manufacturing Genome (`REL_NEXT_OPERATION`, `REL_CAN_RUN_ON`, `REL_CONTAINS`).
3. **Decision-Time Operation Classifier (`affected_operation_selector.py`)**: Partitions operations at `t_resched` into immutable history, running mid-flight work, interrupted active tasks, affected unfinished candidates, and unaffected frozen candidates.
4. **Controlled Scope Expansion (`frozen_operation_manager.py`, `repair_set_builder.py`)**: Resolves precedence, outage, and machine-window collisions iteratively with logged unfreezing reasons.
5. **Compatibility-Aware Reassignment & Repair (`machine_reassignment.py`, `schedule_repair.py`, `repair_optimizer.py`)**: Evaluates compatible alternate machines (`REL_CAN_RUN_ON` + `UnifiedDurationEstimator`) and optimizes repair sequences with DAG topological repair.
6. **Baseline vs Selective Comparison Engine (`selective_rescheduler.py`, `full_rescheduler.py`, `rescheduling_engine.py`)**: Executes causal rolling reactive waves comparing No-Rescheduling (Phase 13), Traditional Full Rescheduling, and Graph-Guided Selective Rescheduling.
7. **Evaluation, Stability, & Explainability (`schedule_change_analyzer.py`, `schedule_stability.py`, `rescheduling_metrics.py`, `rescheduling_explainer.py`, `rescheduling_report.py`)**.
