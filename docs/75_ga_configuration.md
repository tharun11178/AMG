# Phase 11 — Genetic Algorithm Configuration Reference

All GA settings live cleanly in `GAConfig` ([ga_config.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/optimization/genetic_algorithm/ga_config.py)) and can be overridden via CLI flags (`src.optimization.optimization_report`) or Python dataclass instantiation without editing solver code.

---

## Initial Experimental Parameters (`V1`)

| Parameter | Value | Description |
| :--- | :---: | :--- |
| `dataset_version` | `"v1"` | Synthetic factory dataset (`data/processed/v1/`) |
| `population_size` | `50` | Number of candidate chromosomes per generation |
| `generations` | `100` | Maximum evolutionary generations |
| `crossover_probability` | `0.80` | Probability of POX + uniform machine crossover |
| `mutation_probability` | `0.15` | Per-operator sequence & machine mutation probability |
| `elite_count` | `2` | Top unique feasible individuals preserved unaltered |
| `selection_method` | `"tournament"` | Parent selection operator |
| `tournament_size` | `3` | Competitors sampled per tournament draw |
| `objective` | `"makespan"` | Single minimization objective (`makespan`, `total_tardiness`, `total_cost`, `total_energy`) |
| `processing_time_source` | `"ml_selected"` | Hierarchy (`ml_selected` -> `phase7_estimator` -> `fallback`) |
| `seed_with_baselines` | `True` | Inject `FCFS`, `SPT`, `EDD`, `PRIORITY` into initial population |
| `random_seed` | Configurable (`42`, `101`, `202`, `303`, `404`) | Deterministic seed per experiment run |

> [!NOTE]
> These values represent starting experimental defaults, not claimed globally optimal hyperparameters.
