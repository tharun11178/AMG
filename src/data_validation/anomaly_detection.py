"""Explainable statistical and domain-based anomaly detection (non-destructive)."""

import math
import statistics
from typing import Any, Dict, List, Tuple

TARGET_NUMERIC_FIELDS: List[Tuple[str, str]] = [
    ("observations", "processing_time"),
    ("observations", "setup_time"),
    ("observations", "cost"),
    ("observations", "energy_kwh"),
    ("observations", "quantity"),
    ("observations", "machine_workload"),
    ("observations", "material_hardness"),
    ("observations", "machine_speed_factor"),
]


def _quantile(sorted_vals: List[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def detect_anomalies(
    datasets: Dict[str, List[Dict[str, Any]]],
    z_threshold: float = 3.0,
) -> Dict[str, Any]:
    """Flag statistical outliers (IQR, Z-score) and domain anomalies without deleting rows.

    Classifies flags into:
    - INVALID_DATA: violates hard physical/schema rules (e.g., negative cost/time)
    - SUSPICIOUS_DATA: exceeds domain plausibility thresholds (needs review)
    - VALID_EXTREME_OBSERVATION: statistical IQR/Z-score tail explainable by valid extreme inputs
    """
    flagged_records: List[Dict[str, Any]] = []
    field_summaries: Dict[str, Any] = {}

    for table, col in TARGET_NUMERIC_FIELDS:
        rows = datasets.get(table, [])
        vals_with_idx = [
            (idx, float(row[col]), row)
            for idx, row in enumerate(rows)
            if isinstance(row.get(col), (int, float)) and not isinstance(row.get(col), bool)
        ]
        if len(vals_with_idx) < 4:
            continue

        nums = sorted(v for _, v, _ in vals_with_idx)
        q1 = _quantile(nums, 0.25)
        q3 = _quantile(nums, 0.75)
        iqr = q3 - q1
        iqr_low = q1 - 1.5 * iqr
        iqr_high = q3 + 1.5 * iqr

        mean_val = statistics.mean(nums)
        std_val = statistics.stdev(nums) if len(nums) >= 2 else 0.0

        iqr_count = 0
        z_count = 0
        for idx, val, row in vals_with_idx:
            reasons: List[str] = []
            if iqr > 0 and (val < iqr_low or val > iqr_high):
                reasons.append(f"IQR_OUTLIER (outside [{iqr_low:.2f}, {iqr_high:.2f}])")
                iqr_count += 1
            z_score = (val - mean_val) / std_val if std_val > 0 else 0.0
            if abs(z_score) > z_threshold:
                reasons.append(f"Z_SCORE_OUTLIER (z={z_score:.2f})")
                z_count += 1

            # Domain plausibility checks
            domain_suspicious = False
            if col == "processing_time" and val > 300.0:
                reasons.append("DOMAIN_HIGH_DURATION (> 300 min)")
                domain_suspicious = True
            elif col == "setup_time" and val > 90.0:
                reasons.append("DOMAIN_HIGH_SETUP (> 90 min)")
                domain_suspicious = True
            elif col == "energy_kwh":
                power = float(row.get("machine_power_kw", 0.0) or 0.0)
                pt = float(row.get("processing_time", 0.0) or 0.0)
                theoretical_max = power * (pt / 60.0) * 1.65 + 0.5
                if power > 0 and pt > 0 and val > theoretical_max:
                    reasons.append(f"DOMAIN_ENERGY_EXCEEDS_POWER_BOUND (>{theoretical_max:.2f} kWh)")
                    domain_suspicious = True

            if not reasons:
                continue

            if val < 0 or (col == "processing_time" and val <= 0):
                classification = "INVALID_DATA"
            elif domain_suspicious or abs(z_score) > 4.0:
                classification = "SUSPICIOUS_DATA"
            else:
                classification = "VALID_EXTREME_OBSERVATION"

            flagged_records.append(
                {
                    "table": table,
                    "row_index": idx,
                    "record_id": row.get("observation_id", idx),
                    "column": col,
                    "value": val,
                    "classification": classification,
                    "reasons": reasons,
                    "context": {
                        "complexity": row.get("complexity"),
                        "quantity": row.get("quantity"),
                        "tool_condition": row.get("tool_condition"),
                        "machine_workload": row.get("machine_workload"),
                    },
                }
            )

        field_summaries[f"{table}.{col}"] = {
            "q1": round(q1, 3),
            "q3": round(q3, 3),
            "iqr": round(iqr, 3),
            "mean": round(mean_val, 3),
            "std_dev": round(std_val, 3),
            "iqr_outlier_count": iqr_count,
            "z_outlier_count": z_count,
        }

    counts_by_class = {
        "INVALID_DATA": sum(1 for r in flagged_records if r["classification"] == "INVALID_DATA"),
        "SUSPICIOUS_DATA": sum(1 for r in flagged_records if r["classification"] == "SUSPICIOUS_DATA"),
        "VALID_EXTREME_OBSERVATION": sum(
            1 for r in flagged_records if r["classification"] == "VALID_EXTREME_OBSERVATION"
        ),
    }

    return {
        "total_flagged_anomalies": len(flagged_records),
        "counts_by_classification": counts_by_class,
        "field_summaries": field_summaries,
        "flagged_records": flagged_records,
    }
