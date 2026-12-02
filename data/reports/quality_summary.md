# AMG-DM Phase 5 Data Quality Summary (`v1`)

- **Final Revalidation Passed:** `True`
- **Required Missing Value Errors:** `0` (Legitimate Nulls: `1`)
- **Duplicate Issues Detected:** `0`
- **Invalid Foreign Keys:** `0`
- **Manufacturing Logic Issues:** `0`
- **Flagged Anomalies:** `12` (`{'INVALID_DATA': 0, 'SUSPICIOUS_DATA': 0, 'VALID_EXTREME_OBSERVATION': 12}`)
- **Cleaning Actions Applied:** `0`

## Dataset Profiling Overview

| Dataset | Rows | Columns | Complete Row Duplicates |
|---|---:|---:|---:|
| `machines` | 4 | 10 | 0 |
| `materials` | 7 | 7 | 0 |
| `processes` | 6 | 4 | 0 |
| `tools` | 8 | 6 | 0 |
| `products` | 5 | 6 | 0 |
| `orders` | 5 | 7 | 0 |
| `operations` | 25 | 9 | 0 |
| `operation_precedence` | 20 | 2 | 0 |
| `operation_machine_compatibility` | 100 | 5 | 0 |
| `observations` | 150 | 23 | 0 |
| `machine_events` | 15 | 8 | 0 |
