# Phase 12 — NSGA-II Algorithm Design

## 1. Generational Loop (`nsga2_engine.py`)

NSGA-II implements Deb et al.'s elitist $(P_t + Q_t)$ generational replacement loop:

1. **Initialize Population $P_0$ (`population.py`):** Builds `population_size = 50` valid chromosomes combining heuristic seeds (`FCFS`, `SPT`, `EDD`, `PRIORITY`), low-cost / low-energy extreme compatible machine assignments, and randomized topological chromosomes.
2. **Independent 4D Evaluation:** Decodes every chromosome via Phase 11's active precedence-safe decoder, verifies feasibility through Phase 7's `validate_schedule()`, and computes `[makespan, total_tardiness, total_cost, total_energy]`.
3. **Rank & Spread Assignment:** Runs `fast_non_dominated_sort` (Front 1, Front 2, ...) and `compute_crowding_distances` per front.
4. **Offspring Creation $Q_t$:** Uses 2-way crowded-comparison tournament selection (`nsga2_tournament_selection`), POX + uniform machine crossover (`p = 0.80`), and constrained sequence/machine mutation (`p = 0.15`).
5. **Combined Selection $R_t = P_t \cup Q_t$:** Evaluates $Q_t$, merges $100$ individuals into $R_t$, sorts $R_t$ into fronts, and fills $P_{t+1}$ (`50` individuals) front-by-front. When adding the last partial front would exceed `population_size`, survivors are selected by **descending crowding distance**.
6. **Pareto Extraction & Verification:** Extracts Rank-1 feasible schedules (`extract_pareto_front`), verifies mutual non-dominance mathematically, and passes every final schedule through Phase 7's independent validator.

---

## 2. Feasibility-First Elitism

Any feasible solution strictly dominates any infeasible solution (`dominates()`), and combined $R_t = P_t \cup Q_t$ sorting guarantees elite non-dominated schedules can never be lost unless replaced by strictly dominating or better-spread feasible alternatives.
