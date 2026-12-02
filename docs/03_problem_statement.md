# 03 — Problem Statement

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 1 — Project Scope & Factory Definition  
> **Document Purpose:** Clearly explain the manufacturing scheduling and disruption-recovery problem that AMG-DM addresses, in plain, beginner-friendly engineering terms.

---

## 1. Background: Why Manufacturing Scheduling Is Hard

In a **Flexible Job Shop (FJSP)** factory, multiple customer orders compete for a limited set of shared machines (`M01`–`M04`). Each product requires a specific sequence of operations (`4–8` steps), and some operations (such as **Drilling**) can be performed on more than one machine (`M01` CNC Milling or `M03` Drilling Machine).

Even before anything goes wrong, deciding **which machine** should run **which operation** and **at what exact time** is a well-known hard combinatorial problem:

- Assign everything to the fastest or most versatile machine (`M01`), and a bottleneck builds up while other machines sit idle.
- Assign solely for lowest cost (`M03`), and urgent deadlines may be missed.
- Change one operation's timing, and downstream operations in the same order—as well as other orders sharing the same machine—shift like dominoes.

---

## 2. The Core Problem: Static Schedules Break Under Real-World Disruptions

Most introductory scheduling systems assume a **static, predictable world**:

- Every machine works 100% of the time without breaking down.
- Every material arrives exactly at release time.
- Every operation finishes in its exact estimated duration.
- No urgent orders arrive mid-shift.

In reality, manufacturing environments are **dynamic**. When a disruption occurs—for example, `M01` (CNC Milling Machine) unexpectedly breaks down for 90 minutes—the original static schedule immediately becomes **infeasible** or **suboptimal**:

1. Operations scheduled on `M01` during the breakdown cannot run.
2. Downstream operations (like `P04` Drilling or `P05` Grinding on `M04`) sit waiting for unfinished parts from `M01`.
3. Meanwhile, completely unrelated orders (for example, a Shaft turning operation running on `M02` CNC Lathe that does not depend on `M01`) may still be valid.

---

## 3. Limitations of Current Approaches

When a disruption invalidates an active production schedule, traditional systems typically fall into one of two extremes:

### 3.1 Manual Ad-Hoc Adjustments (Right-Shifting by Hand)
A human planner manually pushes delayed operations later in time. While quick for tiny changes, this easily breaks precedence rules, misses opportunities to reroute flexible operations (e.g., moving Drilling from broken `M01` to available `M03`), and yields poor tardiness, cost, and energy outcomes.

### 3.2 Traditional Full Rescheduling
The scheduler discards the remaining schedule and **recomputes everything from scratch** for all unfinished operations across the entire factory.

Although full rescheduling can find a mathematically good new schedule, it often creates serious practical issues:

- **Unnecessary Schedule Changes ("Schedule Nervousness"):** Operations on healthy machines that were completely unaffected by the disruption may be moved to different machines or different start times just because the global optimizer started over.
- **Shop-Floor Confusion & Setup Waste:** Operators, material handlers, and tool-crib teams who already prepared for the original schedule face sudden, unnecessary reassignments.
- **Higher Computational Overhead:** Re-optimizing every single operation in the factory takes longer than repairing only the affected neighborhood—especially as factory size grows.

---

## 4. The Knowledge Representation Gap

A major reason rescheduling tools struggle to tell **what must change** from **what can stay untouched** is that traditional schedules store data in **disconnected flat tables** (an order table, a machine list, and a schedule table). Flat tables do not naturally show the **chain of cause and effect** when something breaks.

When `M01` breaks down or a material is delayed, the system needs to answer questions such as:

- *Which exact operations were assigned to `M01` during the downtime?*
- *Which downstream operations in those same orders depend on them?*
- *Which alternative machines (`M03`, etc.) have compatible capabilities to absorb flexible operations?*
- *Which orders/operations in the factory have **no dependency path** to the disruption and should be left undisturbed?*

---

## 5. How AMG-DM Approaches This Problem

AMG-DM proposes modeling the factory as a **Connected Manufacturing Genome**—a graph structure linking orders, products, operations, processes, machines, materials, tools, dependencies, and schedules.

Using this connected representation, AMG-DM aims to:

1. **Predict** realistic operation outcomes (time, cost, energy, quality risk) rather than relying purely on fixed guesses.
2. **Optimize** initial schedules across multiple competing goals (tardiness, makespan, cost, energy, utilization).
3. **Trace disruption impact** along the graph edges when an event like a machine breakdown occurs.
4. **Selectively repair** only the affected portion of the schedule (expanding the repair scope only if needed to restore feasibility or quality), rather than blindly re-scrambling the entire factory.
5. **Test experimentally** whether this graph-guided selective rescheduling approach improves recovery and stability compared with traditional full rescheduling.

> [!NOTE]
> Whether graph-guided selective rescheduling outperforms full rescheduling on specific metrics is a **research hypothesis** to be tested experimentally in Phases 13–15—not a pre-assumed fact.
