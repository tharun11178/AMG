"""Two-part FJSP Chromosome representation: operation sequence + machine assignment."""

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from src.scheduling.precedence_manager import PrecedenceManager


@dataclass
class ScheduleChromosome:
    """Represents a candidate FJSP schedule as operation sequence & machine assignment genes."""

    operation_sequence: List[str]
    machine_assignment: Dict[str, str]
    repair_count: int = 0
    repair_notes: List[str] = field(default_factory=list)

    def copy(self) -> "ScheduleChromosome":
        return ScheduleChromosome(
            operation_sequence=list(self.operation_sequence),
            machine_assignment=dict(self.machine_assignment),
            repair_count=self.repair_count,
            repair_notes=list(self.repair_notes),
        )

    def canonical_signature(self) -> Tuple[Tuple[str, ...], Tuple[Tuple[str, str], ...]]:
        """Hashable structural signature for duplicate & diversity checks."""
        return (
            tuple(self.operation_sequence),
            tuple(sorted(self.machine_assignment.items())),
        )


def validate_chromosome_structure(
    chromosome: ScheduleChromosome,
    expected_operations: Set[str],
    compatibility_map: Dict[str, Set[str]],
    precedence_manager: PrecedenceManager,
    check_precedence_order: bool = True,
) -> List[str]:
    """Return list of structural violations; empty list means chromosome is strictly valid."""
    errors: List[str] = []
    seq = chromosome.operation_sequence
    counts = Counter(seq)

    missing = sorted(expected_operations - set(counts.keys()))
    if missing:
        errors.append(f"Missing operations in sequence ({len(missing)}): {missing[:5]}")

    duplicates = sorted(op for op, cnt in counts.items() if cnt > 1)
    if duplicates:
        errors.append(f"Duplicate operations in sequence ({len(duplicates)}): {duplicates[:5]}")

    unknown = sorted(set(counts.keys()) - expected_operations)
    if unknown:
        errors.append(f"Unknown operations in sequence ({len(unknown)}): {unknown[:5]}")

    for op_id in sorted(expected_operations):
        m_id = chromosome.machine_assignment.get(op_id)
        if m_id is None:
            errors.append(f"Missing machine assignment for operation {op_id}.")
        elif m_id not in compatibility_map.get(op_id, set()):
            errors.append(f"Incompatible machine {m_id} assigned to operation {op_id}.")

    if check_precedence_order and not missing and not duplicates and not unknown:
        pos = {op_id: idx for idx, op_id in enumerate(seq)}
        for op_id in seq:
            for pred in precedence_manager.get_predecessors(op_id):
                if pred in pos and pos[pred] > pos[op_id]:
                    errors.append(f"Precedence order violated in chromosome: {pred} appears after {op_id}.")

    return errors
