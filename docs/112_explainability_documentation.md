# 112 — Multi-Layer Decision Explainability Documentation

AMG-DM separates explanations cleanly by decision layer so every claim traces directly to persisted records or live solver state:

1. **ML Feature Associations (`ml_models/*/feature_importance.json`)**: Displays normalized linear regression coefficient magnitudes for `processing_time`, `cost`, and `energy`. Explicitly warns that regression weights indicate observational correlation in V1 (`n=150`), NOT causal shop-floor physics. Quality classification omits uncalibrated outputs transparently due to severe defect imbalance (`6` positive labels).
2. **Machine Selection (`machine_reassignment.py`, `REL_CAN_RUN_ON`)**: Documents why each compatible machine candidate was selected or bypassed using earliest gap-free completion time, `UnifiedDurationEstimator` duration, outage avoidance, and Genome compatibility score.
3. **Disruption Propagation (`graph_impact_analyzer.py`, Phase 13 `impact_analyzer.py`)**: Identifies the root machine/operation event, directly hit operations, Genome `REL_NEXT_OPERATION` hop counts, same-machine queue pushes, and order-level completion delays.
4. **Selective Repair & Freezing (`rescheduling_explainer.py`)**: Explains every repaired, reassigned, or preserved operation verbatim via `final_repair_role`, `UnfreezeRecord` conflict rounds (`PRECEDENCE_CONFLICT`, `OUTAGE_OVERLAP`, `MACHINE_BARRIER_COLLISION`), and frozen invariance locks.
5. **Pareto Multi-Objective Trade-Offs (`optimization_service.py`)**: Contrasts opposing extreme schedules (`NSGA2_v1_S404_PF01` fastest makespan vs `PF14` lowest cost/energy) while explicitly refusing to assert one universally best schedule without stakeholder weights.
