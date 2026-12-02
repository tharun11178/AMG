# Phase 11 — Selection, Crossover, Mutation & Elitism

## 1. Parent Selection (`selection.py`)

Uses **Tournament Selection** (`tournament_size = 3`):
- Draws `k = 3` distinct individuals uniformly at random from the current evaluated population.
- Compares competitors using lexicographic tuple `(is_feasible, fitness, -objective_value)` and returns a deep copy of the winner's chromosome.
- Balances selection pressure cleanly: strong schedules win most tournaments while maintaining genetic diversity among lower-ranked individuals.

---

## 2. Crossover (`crossover.py`)

Applied with `crossover_probability = 0.80` independently across both chromosome halves:
1. **Operation Sequence — Precedence-Preserving Order Crossover (`_pox_sequence`)**:
   - Randomly partitions the order set (`O001`–`O005`) into a non-empty subset `chosen_orders`.
   - Copies exact slot positions of operations belonging to `chosen_orders` from Parent 1 into Child 1 (and from Parent 2 into Child 2).
   - Fills empty slots in the exact relative sequence those remaining operations appear in the other parent.
   - Because intra-order operations stay in relative order and missing/duplicate genes cannot occur, valid sequences are formed cleanly; `repair_chromosome()` guarantees any residual cross-order precedence ordering.
2. **Machine Assignment — Uniform Crossover**:
   - Independently assigns each operation's machine from Parent 1 (`p = 0.5`) or Parent 2 (`p = 0.5`). Since both parents hold compatible machines, children automatically remain 100% compatible.

---

## 3. Mutation (`mutation.py`)

Applied independently (`mutation_probability = 0.15` for sequence, `0.15` for machines):
- **Sequence Mutation (`mutate_sequence`)**: Performs a random swap between two operations or removes and re-inserts one operation, then runs `repair_chromosome()` to restore topological order if an arc inverted.
- **Machine Mutation (`mutate_machine_assignment`)**: Chooses one flexible operation (`> 1` compatible machine) and switches to a different valid alternative from `compatibility_map[op_id]`. Never assigns an incompatible machine.

---

## 4. Elitism (`elitism.py`)

`preserve_elites()` sorts the generation descending by `(is_feasible, fitness, -objective_value)` and copies the top `elite_count = 2` **unique** chromosome signatures directly into the next generation before crossover/mutation fills the remaining `48` slots. In addition, `GeneticAlgorithmEngine` maintains a separate `best_ever` archive so no best schedule is ever lost.
