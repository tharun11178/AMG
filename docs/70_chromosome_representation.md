# Phase 11 — Chromosome & Gene Representation

## 1. Two-Part FJSP Chromosome Structure

Because Flexible Job Shop Scheduling (FJSP) requires solving **two coupled decisions simultaneously**—which compatible machine executes each operation, and in what order ready operations claim machine slots—Phase 11 adopts a two-part `ScheduleChromosome` ([chromosome.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/genetic_algorithm/chromosome.py)):

1. **`operation_sequence: List[str]` (Operation Sequencing Chromosome)**:
   - An ordered permutation of all $N = 25$ unique `operation_id` strings (e.g., `["O001-01", "O002-01", "O001-02", ...]`).
   - Each **gene** is an `operation_id` defining dispatching consideration priority when multiple operations are precedence-ready simultaneously.
2. **`machine_assignment: Dict[str, str]` (Machine Routing Chromosome)**:
   - Maps every `operation_id` to one compatible `machine_id` (`{"O001-01": "M01", "O001-02": "M02", ...}`).
   - Each gene selects a resource strictly from the Phase 6 Manufacturing Genome `REL_CAN_RUN_ON` compatibility set.

---

## 2. Why Two-Part Representation Fits AMG-DM

- **Direct Reusability**: Converts seamlessly to/from Phase 7 `BuiltSchedule` (`encode_schedule_to_chromosome()` / `decode_chromosome()`).
- **Decoupled Crossover & Mutation**: Sequencing genes use order-preserving permutation operators (`POX`), while routing genes use discrete compatible-set operators without creating broken permutations.
- **No Machine Flexibility Loss**: In V1 (`25` operations across `4` machines), `14` operations have `2` compatible machines while `11` have `1` required machine; `machine_assignment` naturally focuses search onto flexible operations while holding single-machine assignments invariant.

---

## 3. Structural Validity Rules (`validate_chromosome_structure`)

A chromosome is valid if and only if:
1. Every expected operation appears **exactly once** (no missing, duplicate, or unknown IDs).
2. Every operation has an assigned machine belonging to `compatibility_map[operation_id]`.
3. Every predecessor operation appears earlier than all of its successors in `operation_sequence` (checked when `check_precedence_order=True`).
