# 28 — Cleaning Rules & Governance Decisions

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 5 — Data Cleaning & Validation  
> **Document Purpose:** Document every approved cleaning rule, why unsafe "auto-fixes" are prohibited, and how every modification is audited.

---

## 1. Core Cleaning Principles

1. **Never overwrite raw/synthetic source files:** Input CSVs under `data/synthetic/v1/` are read-only; cleaned CSVs are written strictly to `data/processed/v1/`.
2. **Never blindly impute missing values with `0`:** Missing `processing_time = 0` or `quantity = 0` is physically false and corrupts ML training and scheduling constraints.
3. **Never silently delete conflicting duplicate IDs or anomalous rows:** Conflicting primary keys must fail strict revalidation rather than arbitrarily keeping one row.

---

## 2. Approved Cleaning Rules (`cleaning.py`)

| Method ID | Condition | Transformation Applied | Rationale |
|---|---|---|---|
| `STRING_WHITESPACE_TRIM` | String value has leading/trailing spaces (`val != val.strip()`) | Strips outer whitespace | Prevents false foreign-key or enum mismatches caused by CSV formatting whitespace. |
| `PARENT_ORDER_QUANTITY_RECOVERY` | Optional `operations.quantity` or `operations.batch_size` is `None` while parent `order_id` exists | Sets value equal to `orders[order_id].quantity` | Single-batch operations process the parent order's exact quantity; safe deterministic recovery. |
| `EXACT_DUPLICATE_ROW_REMOVAL` | Entire row is 100% identical across every column to an earlier row | Retains first row, removes redundant copy | Eliminates pure export duplication without losing any distinct information. |

*(Conflicting PKs—same ID with differing attribute values—are intentionally **not** auto-removed so strict revalidation surfaces the conflict.)*

---

## 3. Audit Log Format (`cleaning_summary.json`)

Every single modification writes a structured entry containing:
- `table`
- `row_index`
- `column`
- `original_value`
- `new_value`
- `reason`
- `cleaning_method`
