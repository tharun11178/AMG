# 04 — Research Objectives, Hypothesis & Success Criteria

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 1 — Project Scope & Factory Definition  
> **Document Purpose:** Define the research focus, research question, proposed selective rescheduling methodology, optimization objectives, and measurable success criteria.

---

## 1. Proposed Research Focus

**Graph-Guided Selective Rescheduling for Adaptive Manufacturing**

AMG-DM explores how a connected graph representation of a factory (the **Manufacturing Genome**) can guide intelligent, localized schedule repairs when unexpected disruptions occur—balancing **fast recovery** against **schedule stability**.

---

## 2. Research Question & Hypothesis Framing

### Primary Research Question

> **"Can a graph-guided selective rescheduling framework improve manufacturing recovery after disruptions while reducing unnecessary schedule changes compared with traditional full rescheduling approaches?"**

### Epistemic & Academic Integrity Note

> [!IMPORTANT]
> - This research question defines a **working research hypothesis**, **not** an established result.
> - AMG-DM does **not** claim novelty or superiority prior to experimental validation.
> - Formal **novelty verification** must be conducted through a structured **literature review** in a later research phase (examining prior work on dynamic FJSP rescheduling, graph-based scheduling, right-shift repair, and schedule stability metrics).
> - All comparative experiments in Phase 14–15 must report both improvements and limitations transparently, including cases where full rescheduling outperforms selective repair.

---

## 3. Proposed Research Direction: Graph-Guided Selective Rescheduling with Scope Expansion

When a disruption occurs during simulated factory execution (for example, a breakdown of `M01`), the proposed framework follows a **9-step selective repair workflow**:

1. **Detect the disruption:** Receive a disruption event from the factory simulator (e.g., `M01` fails at `t = 150 min` for `60 min`).
2. **Identify the affected entity:** Pinpoint the disrupted machine, operation, tool, or material node in the Manufacturing Genome.
3. **Analyze manufacturing relationships:** Traverse graph connections (precedence edges, machine assignment edges, resource/tool edges, and compatibility edges).
4. **Identify directly and indirectly affected operations:**
   - *Directly affected:* Operations currently running on or queued on the broken machine during the downtime window.
   - *Indirectly affected:* Downstream operations in the same orders that depend on delayed operations, or operations blocked by downstream resource conflicts.
5. **Create an affected operation set:** Form a bounded sub-problem (`Affected Set`) containing only the operations eligible for repair, while keeping completed and unaffected operations **locked**.
6. **Attempt selective schedule repair:** Re-route or re-time only the operations in the affected operation set (respecting all 12 constraints, such as moving flexible `P04` Drilling operations from broken `M01` to available `M03`).
7. **Validate the repaired schedule:** Verify that all precedence, compatibility, capacity, release-time, and immutability constraints hold.
8. **Expand the repair scope if necessary:** If the initial bounded repair cannot produce a feasible schedule or produces unacceptable tardiness/makespan degradation, progressively expand the affected operation set (e.g., one more hop in the dependency/machine neighborhood) and re-attempt repair.
9. **Compare the result with full rescheduling:** Benchmark the repaired schedule against a traditional full rescheduling baseline across recovery quality (makespan, tardiness, cost, energy), computation/recovery time, and **schedule stability** (number of operations whose machine or start time changed unnecessarily).

### Conceptual Workflow Diagram

```mermaid
flowchart TD
    A["1. Detect Disruption Event"] --> B["2. Identify Affected Machine, Operation, or Resource"]
    B --> C["3. Traverse Manufacturing Genome Relationships"]
    C --> D["4. Identify Directly & Indirectly Affected Operations"]
    D --> E["5. Build Bounded Affected Operation Set"]
    E --> F["6. Attempt Selective Schedule Repair"]
    F --> G["7. Validate Constraints & Repair Quality"]
    G -->|"Infeasible or Poor Recovery"| H["8. Expand Repair Scope Neighborhood"]
    H --> F
    G -->|"Valid & Acceptable"| I["9. Compare vs. Traditional Full Rescheduling"]
```

---

## 4. Future Optimization Objectives

Across initial scheduling (Phases 7, 11, 12) and adaptive rescheduling (Phase 14), AMG-DM focuses on seven core objectives:

| Objective | Focus Area | Direction | Beginner-Friendly Explanation |
|---|---|---|---|
| **1. Total Tardiness** | Delivery reliability | Minimize | Total minutes by which orders finish past their due dates. |
| **2. Makespan** | Overall throughput | Minimize | Total elapsed time until the last operation of all orders completes. |
| **3. Production Cost** | Economic efficiency | Minimize | Total operating cost in INR (`₹`) incurred across all scheduled operations. |
| **4. Energy Consumption** | Sustainability | Minimize | Total electrical energy in `kWh` consumed by machines during production. |
| **5. Machine Utilization** | Asset efficiency | Maximize | Fraction of available horizon time that machines spend actively processing rather than idling. |
| **6. Unnecessary Schedule Changes** | Schedule stability | Minimize | Number of unaffected operations moved to a different machine or shifted in start time during rescheduling. |
| **7. Disruption Recovery Time** | Responsiveness | Minimize | Time required to generate a valid repaired schedule and recover stable factory execution. |

---

## 5. Measurable Success Criteria

To evaluate whether AMG-DM succeeds as a final-year engineering research project, completion will be judged against the following **concrete, verifiable criteria** (without inventing arbitrary numeric thresholds before baseline experiments are run):

1. **Generate valid manufacturing datasets:** Synthetic datasets pass schema, range, unit, and referential-integrity validation checks with zero invalid references.
2. **Construct valid manufacturing relationships:** The Manufacturing Genome accurately links all orders, products, operations, processes, machines, materials, tools, and dependencies without missing or contradictory edges.
3. **Produce feasible schedules:** Baseline and optimized schedulers generate schedules with zero constraint violations.
4. **Respect operation precedence constraints:** Every scheduled operation starts strictly at or after the completion time of its predecessor operation(s).
5. **Respect machine capacity constraints:** No machine executes more than one operation at any overlapping point in time, and every operation runs only on a compatible machine.
6. **Predict manufacturing outcomes and evaluate models:** ML models for processing time, cost, energy, and quality risk are trained on synthetic data and evaluated using standard train/validation/test metrics (e.g., MAE, RMSE, $R^2$, or F1/AUC as appropriate).
7. **Compare scheduling algorithms:** Single-objective (GA) and multi-objective (NSGA-II) approaches are compared against a baseline scheduler using documented trade-off metrics.
8. **Simulate manufacturing disruptions:** The simulator cleanly injects disruption events (starting with machine breakdown) and updates machine/order states accurately.
9. **Recover from disruptions:** Both selective repair and full rescheduling produce valid, constraint-respecting post-disruption schedules while keeping completed operations untouched.
10. **Compare selective repair with full rescheduling:** Controlled experiments run both methods on identical disruption scenarios and log recovery quality, runtime, and stability metrics.
11. **Measure schedule stability:** Quantitative stability metrics (such as fraction/count of changed machine assignments and start-time deviations) are computed and compared.
12. **Report experiments transparently:** All results—including statistical variation, trade-offs, failure modes, and cases where full rescheduling performs better—are presented honestly in documentation and the final dashboard.
