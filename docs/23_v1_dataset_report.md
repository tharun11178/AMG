# 23 — V1 Dataset Generation Report

> **Project:** AMG-DM — Adaptive Manufacturing Genome for Dynamic Manufacturing  
> **Phase:** Phase 4 — Synthetic Dataset Generator  
> **Document Purpose:** Summarize the actual generated `V1` dataset (`data/synthetic/v1/`, `seed=42`), exact row counts, target distributions, and representative records.

---

## 1. Generation Summary

- **Command Executed:** `python -m src.data_generation.generator --version v1 --seed 42`
- **Output Directory:** `data/synthetic/v1/`
- **Random Seed:** `42`
- **Data Provenance:** `synthetic`
- **Validation Status:** `Passed` (`is_valid = true`, `0` errors, `0` warnings)

---

## 2. Generated Files & Observed Row Counts

| File | Category | Row Count | Notes |
|---|---|---:|---|
| `machines.csv` | Master | `4` | `M01`–`M04` (Milling, Turning, Drilling, Grinding) |
| `materials.csv` | Master | `7` | `MAT001`–`MAT007` (Aluminum through Brass) |
| `processes.csv` | Master | `6` | `PRC001`–`PRC006` (Cutting through Inspection) |
| `tools.csv` | Master | `8` | `T001`–`T008` covering all 6 processes |
| `products.csv` | Master | `5` | `PRD001`–`PRD005` (Shaft, Bracket, Gear, Plate, Housing) |
| `orders.csv` | Transactional | `5` | `O001`–`O005` matching Phase 1 baseline |
| `operations.csv` | Transactional | `25` | `4–6` ops per order (Shaft 5, Bracket 4, Gear 6, Plate 4, Housing 6) |
| `operation_precedence.csv` | Transactional | `20` | Sequential acyclic edges across the 5 orders |
| `operation_machine_compatibility.csv` | Transactional | `100` | `25 operations × 4 machines` |
| `observations.csv` | ML Observation | `150` | Across `10` scenarios (`SC001`–`SC010`) and 4 operating regimes |
| `machine_events.csv` | Dynamic Event | `15` | `11` `BREAKDOWN`, `2` `MAINTENANCE`, `1` `REPAIR`, `1` `MATERIAL_DELAY` |
| `dataset_manifest.json` | Provenance | `—` | Version, config hash (`sha256`), seed, and row counts |
| `validation_report.json` | QA Artifact | `—` | Complete automated validation output |

---

## 3. Observed V1 ML Target Summary (`observations.csv`, `n = 150`)

| Target Variable | Unit | Min | Mean | Max |
|---|---|---:|---:|---:|
| `processing_time` | `min` | `10.17` | `35.13` | `83.58` |
| `cost` | `INR` | `75.81` | `289.25` | `719.77` |
| `energy_kwh` | `kWh` | `0.42` | `2.88` | `8.81` |
| `quality_label` | `{0, 1}` | `0` | `0.04` (`4.0%` defect rate) | `1` |

---

## 4. Representative Sample Records (Observed from `data/synthetic/v1/`)

### `machines.csv`
```csv
machine_id,machine_name,machine_type,speed_factor,hourly_cost,power_kw,reliability,availability,machine_age,status
M01,CNC Milling,Milling,1.0,500.0,8.0,0.95,0.98,5,IDLE
M02,CNC Lathe,Turning,1.1,450.0,7.0,0.96,0.97,4,IDLE
M03,Drilling Machine,Drilling,0.9,250.0,4.0,0.94,0.96,7,IDLE
```

### `orders.csv`
```csv
order_id,product_id,quantity,release_time,due_time,priority,order_status
O001,PRD001,20,0.0,480.0,3,PENDING
O002,PRD002,15,30.0,600.0,2,PENDING
O003,PRD003,10,60.0,720.0,2,PENDING
```

### `observations.csv`
```csv
observation_id,operation_id,scenario_id,process_id,machine_id,machine_type,product_id,material_id,quantity,complexity,material_hardness,machine_speed_factor,machine_hourly_cost,machine_power_kw,tool_condition,machine_workload,setup_time,batch_size,shift,processing_time,cost,energy_kwh,quality_label
OBS00001,O001-01,SC001,PRC001,M01,Milling,PRD001,MAT003,20,2,180.0,1.0,500.0,8.0,0.9,0.24,5.1,20,SHIFT_1,26.0,254.55,2.513,1
OBS00002,O003-01,SC002,PRC001,M02,Turning,PRD003,MAT004,10,4,240.0,1.1,450.0,7.0,0.89,0.88,5.8,10,SHIFT_1,26.32,222.29,2.274,0
OBS00003,O002-03,SC003,PRC004,M03,Drilling,PRD002,MAT001,15,2,70.0,0.9,250.0,4.0,0.42,0.66,6.8,15,SHIFT_2,26.53,146.0,1.165,0
```

### `machine_events.csv`
```csv
event_id,machine_id,event_type,start_time,duration,severity,description,scenario_id
E001,M01,BREAKDOWN,165.0,45.0,HIGH,Servo drive overload fault,SC001
E002,M04,BREAKDOWN,60.0,60.0,CRITICAL,Servo drive overload fault,SC002
E003,M04,BREAKDOWN,270.0,75.0,MEDIUM,Unexpected spindle motor trip during machining,SC003
```
