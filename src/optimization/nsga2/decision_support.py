"""Post-hoc Multi-Objective Decision Support utility over extracted Pareto fronts."""

import math
from typing import Dict, List

from src.optimization.nsga2.pareto_extractor import ParetoSolution


def summarize_pareto_tradeoffs(pareto_solutions: List[ParetoSolution]) -> Dict[str, object]:
    """Identify distinct operational trade-off picks without collapsing NSGA-II search to fixed weights."""
    if not pareto_solutions:
        return {"pareto_count": 0, "selections": {}}

    fastest = min(pareto_solutions, key=lambda s: (s.makespan, s.total_cost, s.total_energy))
    lowest_tardiness = min(pareto_solutions, key=lambda s: (s.total_tardiness, s.makespan, s.total_cost))
    lowest_cost = min(pareto_solutions, key=lambda s: (s.total_cost, s.total_energy, s.makespan))
    lowest_energy = min(pareto_solutions, key=lambda s: (s.total_energy, s.total_cost, s.makespan))

    # Post-hoc balanced pick via min-max normalized Euclidean distance to utopia point (0,0,0,0 in norm space)
    mins = [
        min(s.makespan for s in pareto_solutions),
        min(s.total_tardiness for s in pareto_solutions),
        min(s.total_cost for s in pareto_solutions),
        min(s.total_energy for s in pareto_solutions),
    ]
    maxs = [
        max(s.makespan for s in pareto_solutions),
        max(s.total_tardiness for s in pareto_solutions),
        max(s.total_cost for s in pareto_solutions),
        max(s.total_energy for s in pareto_solutions),
    ]

    def _utopia_distance(sol: ParetoSolution) -> float:
        vals = [sol.makespan, sol.total_tardiness, sol.total_cost, sol.total_energy]
        sq = 0.0
        for v, lo, hi in zip(vals, mins, maxs):
            span = hi - lo
            norm = (v - lo) / span if span > 1e-12 else 0.0
            sq += norm * norm
        return math.sqrt(sq)

    balanced = min(pareto_solutions, key=lambda s: (_utopia_distance(s), s.makespan, s.total_cost))

    return {
        "pareto_count": len(pareto_solutions),
        "objective_ranges": {
            "makespan_min_max": [mins[0], maxs[0]],
            "tardiness_min_max": [mins[1], maxs[1]],
            "cost_min_max": [mins[2], maxs[2]],
            "energy_min_max": [mins[3], maxs[3]],
        },
        "selections": {
            "fastest_schedule": {
                **fastest.to_summary_dict(),
                "decision_rule": "Minimum Makespan (min), tie-broken by Cost then Energy.",
            },
            "lowest_tardiness_schedule": {
                **lowest_tardiness.to_summary_dict(),
                "decision_rule": "Minimum Total Tardiness (min), tie-broken by Makespan then Cost.",
            },
            "lowest_cost_schedule": {
                **lowest_cost.to_summary_dict(),
                "decision_rule": "Minimum Total Cost (INR), tie-broken by Energy then Makespan.",
            },
            "lowest_energy_schedule": {
                **lowest_energy.to_summary_dict(),
                "decision_rule": "Minimum Total Energy (kWh), tie-broken by Cost then Makespan.",
            },
            "balanced_utopia_schedule": {
                **balanced.to_summary_dict(),
                "utopia_distance": round(_utopia_distance(balanced), 4),
                "decision_rule": "Minimum min-max normalized Euclidean distance to ideal Pareto utopia point (post-hoc aid).",
            },
        },
        "preference_note": (
            "All listed schedules are mutually non-dominated; final selection depends on factory operational priorities."
        ),
    }
