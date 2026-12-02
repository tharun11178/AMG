# 18 — Dataset Size & Scaling Strategy

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 3 — Factory Dataset Design  
> **Document Purpose:** Evaluate and define the three progressive dataset tiers (V1 Debugging, V2 Development, V3 Research) so AMG-DM develops smoothly from transparent debugging to statistically meaningful experiments.

---

## 1. Three-Tier Dataset Scaling Plan

| Component | V1 — Debugging Dataset | V2 — Development Dataset | V3 — Research Dataset |
|---|---:|---:|---:|
| **Machines** | `4` (`M01`–`M04`) | `8–12` | `15–30` *(recommended `16–20` initially)* |
| **Product Types** | `5` (`PRD001`–`PRD005`) | `5–10` | `10–20` |
| **Orders** | `5` (`O001`–`O005` per scenario) | `~100` (across scenarios) | `500–2,000` (across scenarios) |
| **Operations** | `20–40` (`25` in baseline) | `500–1,000` | `5,000–20,000` |
| **ML Observations** | `100–300` (across ~10–15 debug runs) | `3,000–8,000` | `20,000–100,000` *(recommended `25,000–40,000`)* |
| **Disruption Events / Scenarios** | `10–20` disruption events | `100–300` events | `500+` scenarios |
| **Primary Purpose** | Manual inspection, schema checks, graph debugging, constraint validation | ML training/eval, GA & NSGA-II tuning, simulator & repair testing | Statistical hypothesis testing (`Selective` vs. `Full`), scalability & regime studies |

> [!NOTE]
> These figures are **planning estimates**, not rigid mandates. Exact row counts will adapt to laptop hardware limits, GA/NSGA-II runtime, and observed ML learning curves in Phases 4–14.

---

## 2. Critical Feasibility Review & Recommendations

### V1 — Debugging Dataset (Recommended Target: Exact Baseline + 10–15 Mini Runs)
- **Why it is essential:** With `4` machines, `5` orders, and `25` operations, a student/researcher can inspect **every single row, Gantt bar, and graph edge by eye**. Bugs in precedence or constraint checking show up immediately.
- **How `100–300` observations arise from `25` operations:** Running the `25`-operation baseline across `5–12` tiny debugging scenarios (`SC001`–`SC012`) yields `125–300` observations—enough to verify the ML pipeline end-to-end without waiting minutes for training.

### V2 — Development Dataset (Recommended Target: `10` Machines, `8` Products, `~5,000` Observations)
- **Why it is essential:** `100–300` observations in V1 is far too small to train reliable non-linear ML models (`XGBoost` / `RandomForest`) or test multi-hop graph neighborhoods.
- **Feasibility:** `500–1,000` operations per large scenario (or `100` orders spread across multiple scenario batches) and `3,000–8,000` observations train `scikit-learn` / `xgboost` models in a few seconds on a standard student laptop while keeping SQLite and NetworkX responsive.

### V3 — Research Dataset (Recommended Target: `16–20` Machines, `25,000–40,000` Observations, `500` Scenarios)
- **Feasibility Warning on Upper Bounds (`30` machines, `20,000` ops, `100,000` obs):**
  - If a *single* scheduling instance contains `20,000` operations, running `NSGA-II` + `Full Rescheduling` across `500` scenarios on a single CPU could take many hours or days!
  - **Recommended Research Structure:** Instead of `20,000` operations in *one* shift, structure V3 as **`500+` independent scheduling scenarios**, each containing `15–25` machines and `150–400` operations (`30–60` orders per scenario). Across `500` scenarios, that naturally produces `75,000–200,000` candidate execution records (from which `25,000–50,000` clean `observations.csv` rows are sampled/recorded) while keeping each individual GA/NSGA-II/Rescheduling solve fast enough (seconds per scenario) to run thorough paired statistical comparisons!
