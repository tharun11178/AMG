# 104 — Schedule Repair Optimization Algorithm

## 1. Hybrid Subset Optimizer (`repair_optimizer.py`)
Both Selective Repair (over the Genome-selected + expanded subset) and Full Rescheduling (over all movable operations) use the identical `optimize_operation_subset` solver:
- **Deterministic Seeders**: Planned start order, Earliest Due Date (EDD), Shortest Processing Time (SPT), and Priority order, each decoded with both greedy compatibility machine selection (`machine_overrides=None`) and original-machine preservation.
- **Evolutionary Search**: Fixed `population_size`, `generations`, `crossover_probability`, `mutation_probability`, and `elite_count` driven by seeded `random.Random(seed)`.
- **Order Crossover + Precedence Repair**: Applies OX crossover on the subset sequence followed immediately by `_topological_sort_subset` so zero DAG precedence cycles or inversions survive.
- **Machine Mutation**: Mutates individual operations among their Genome `REL_CAN_RUN_ON` machines or switches into greedy earliest-completion mode.

## 2. Objective & Tie-Breaking
- Candidate schedules are verified at evaluation time using `validate_rescheduled_solution`.
- Primary objective minimizes `makespan + 2.0 * total_tardiness`.
- Selective mode optionally applies `change_penalty_weight` only among feasible repair candidates to avoid shifting operations within the repair set unless recovery improves.
