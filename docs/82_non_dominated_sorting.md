# Phase 12 — Pareto Dominance & Fast Non-Dominated Sorting

## 1. Pareto Dominance (`dominates`)

Under feasibility-first minimization of 4 objectives $f = (f_1, f_2, f_3, f_4)$:
Schedule **A dominates B** (`A ≺ B`) if and only if:
1. $A$ is feasible and $B$ is infeasible (**OR** both share equal feasibility status), **and**
2. $f_m(A) \le f_m(B)$ for all $m \in \{1, 2, 3, 4\}$ (no worse in any objective), **and**
3. $\exists m \in \{1, 2, 3, 4\}$ such that $f_m(A) < f_m(B)$ (strictly better in at least one objective).

Two schedules with identical objective vectors do **not** dominate each other (`dominates(A, A) == False`).

---

## 2. Fast Non-Dominated Sorting (`fast_non_dominated_sort`)

Implemented in [non_dominated_sorting.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/nsga2/non_dominated_sorting.py):
1. For each individual $p$: record the set $S_p$ of solutions dominated by $p$ and count $n_p$ of solutions dominating $p$.
2. Individuals with $n_p = 0$ form **Front 1** (`rank = 1` — Pareto optimal within the population).
3. Iteratively peel fronts: decrement $n_q$ for every $q \in S_p$ of current-front members; those reaching $n_q = 0$ form **Front 2**, **Front 3**, etc.
4. Handles equal vectors cleanly (mutually non-dominated ties share the same front) and handles empty populations safely.
