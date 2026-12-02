# 27 — Data Quality Metrics & Anomaly Detection

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 5 — Data Cleaning & Validation  
> **Document Purpose:** Define the profiling metrics and explainable anomaly detection rules used to distinguish invalid data, suspicious data, and valid extreme manufacturing observations.

---

## 1. Profiling Metrics (`profiling.py`)

For every table, Phase 5 records:
- **Structural Metrics:** `num_rows`, `num_columns`, `column_names`, `duplicate_complete_rows`.
- **Per-Column Completeness & Cardinality:** `expected_type`, `missing_count`, `missing_pct`, `unique_count`.
- **Numeric Distributions:** `min`, `max`, `mean`, `median`, `std_dev`.
- **Categorical Distributions:** `top_distribution` (frequency counts).

---

## 2. Explainable Anomaly Detection (`anomaly_detection.py`)

Numeric features inspected: `processing_time`, `setup_time`, `cost`, `energy_kwh`, `quantity`, `machine_workload`, `material_hardness`, and `machine_speed_factor`.

### Detection Methods
1. **IQR Rule:** Flags values outside $[Q_1 - 1.5 \cdot \text{IQR},\; Q_3 + 1.5 \cdot \text{IQR}]$.
2. **Z-Score Rule:** Flags values where $|z| = \frac{|x - \mu|}{\sigma} > 3.0$.
3. **Domain Plausibility Rules:**
   - `processing_time > 300.0 min`
   - `setup_time > 90.0 min`
   - `energy_kwh > machine_power_kw * (processing_time / 60) * 1.65 + 0.5`

### Three-Way Classification Policy

| Classification | Meaning | Action Taken |
|---|---|---|
| **`INVALID_DATA`** | Violates hard physical/schema rules (e.g., `cost < 0` or `processing_time <= 0`). | Rejected by Range Validation (blocks export in strict mode). |
| **`SUSPICIOUS_DATA`** | Passes basic schema bounds but exceeds domain plausibility bounds (e.g., `processing_time = 450 min` or energy exceeding power rating) or $|z| > 4.0$. | Flagged in `anomaly_report.json` for human/engineering inspection; **never silently deleted**. |
| **`VALID_EXTREME_OBSERVATION`** | Lies in the statistical tail (IQR / $3 < |z| \le 4$) while staying physically plausible—e.g., high-complexity (`4–5`) operations under high congestion (`0.62–0.94`) and worn tools. | Flagged for transparency and **retained intact** in `data/processed/v1/` so ML models learn genuine tail behavior. |
