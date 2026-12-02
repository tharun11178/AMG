# Phase 10 — Residual & Subgroup Error Analysis

> [!NOTE]
> Residual analysis ($\text{Residual} = \text{Actual} - \text{Predicted}$) diagnoses error structure, bias, and subgroup weaknesses on the evaluated synthetic records. It does **not** prove causal or physical model correctness.

---

## 1. Regression Residual Diagnostics (Test Split, `n = 30`)

| Target | Model | Mean Residual | Residual Std | Median Residual | Min / Max Residual | 90th Pct Abs Error | Bias Classification | Corr(Pred, Res) | Corr(`setup_time`, Res) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: |
| `processing_time` | `linear_regression` | +0.9801 | 4.5625 | +0.2797 | -5.3586 / +11.415 | 6.9483 | `systematic_underprediction` | 0.5049 | 0.485 |
| `processing_time` | `random_forest` | +1.7462 | 5.0059 | +1.0215 | -9.9116 / +11.0787 | 9.9169 | `systematic_underprediction` | 0.0309 | 0.0708 |
| `cost` | `linear_regression` | +4.2951 | 30.3249 | -1.4225 | -45.3762 / +87.7184 | 50.9694 | `approximately_unbiased` | 0.4424 | 0.5266 |
| `cost` | `random_forest` | +7.1331 | 35.0898 | -3.3379 | -59.0246 / +81.6577 | 62.435 | `systematic_underprediction` | 0.1366 | 0.2312 |
| `energy_kwh` | `linear_regression` | +0.0364 | 0.4181 | -0.0133 | -0.6531 / +1.1732 | 0.6749 | `approximately_unbiased` | 0.4786 | 0.5293 |
| `energy_kwh` | `random_forest` | +0.092 | 0.4571 | +0.0338 | -0.7264 / +1.1119 | 0.7572 | `systematic_underprediction` | 0.0802 | 0.171 |

### Systematic Patterns Found in Residuals
1. **Linear Residual Correlation at High Scales**: For `linear_regression`, residuals correlate positively with `predicted_value` (`0.44`–`0.50`) and `setup_time` (`0.48`–`0.53`). Because true simulated machining formulas include multiplicative/nonlinear interactions (high setup + high quantity/complexity), Ridge linear models slightly **underpredict** upper-tail extreme jobs (e.g., `OBS00092` in `SC002`, `PRC002` Turning: actual `71.46` min vs predicted `60.045` min, residual `+11.415`; actual cost `586.53` INR vs `498.8116` INR, residual `+87.7184`; actual energy `6.258` kWh vs `5.0848` kWh, residual `+1.1732`).
2. **Random Forest Downward Compression**: Because decision trees average leaf subsets within `max_depth=6`, `random_forest` exhibits even larger average underprediction on high-magnitude Test operations (`+1.7462` min mean residual, `+7.1331` INR cost residual, `+0.092` kWh energy residual) and larger 90th-percentile error than `linear_regression` across all three targets.

---

## 2. Manufacturing Subgroup Error Analysis (4-Fold Out-of-Fold CV, `n = 120`, Minimum Reliable Subgroup Size = 5)

To inspect statistically reliable subgroup sample sizes (`n >= 5`) without touching Test, `error_analysis_cv_oof` aggregates out-of-fold predictions across the 8 non-test scenarios (`120` rows):

### 2.1 By Process (`process_id`) — `linear_regression` OOF MAE (`n >= 5` reliable)
- **Lowest Error Processes**: `PRC001` (`n=31`: `2.9155` min, `23.73` INR, `0.4048` kWh), `PRC006` (`n=24`: `3.0934` min, `17.40` INR, `0.3044` kWh), `PRC004` (`n=29`: `3.1683` min, `25.00` INR, `0.3946` kWh).
- **Hardest Processes**: `PRC003` (`n=14`: **`7.5855` min**, **`63.623` INR**, **`1.2982` kWh**) and `PRC005` (`n=9`: `7.179` min, `38.733` INR, `0.5014` kWh). Notice that `PRC003` errors are more than double `PRC001`—indicating steeper nonlinear/high-power dynamics in `PRC003` operations.

### 2.2 By Operation Complexity (`operation_complexity`) — `linear_regression` OOF MAE
- Levels `1–3` (`n=22–23` each): `2.26`–`3.56` min MAE (`0.29`–`0.49` kWh).
- Complexity `4` (`n=32`): `4.651` min MAE (slight positive bias `+1.4928` min underprediction).
- Complexity `5` (`n=21`): **`6.7959` min** MAE, **`53.6959` INR** cost MAE, **`0.8138` kWh** energy MAE — confirming that high-complexity operations produce roughly twice the average error of mid-complexity operations.

### 2.3 By Machine Type & Workload Tier
- **Machine Type (`n=18–51`)**: `Drilling` shows the tightest linear errors (`3.0399` min, `20.53` INR, `0.3238` kWh), while `Grinding` (`5.3616` min time MAE) and `Milling` (`34.43` INR cost MAE, `0.6294` kWh energy MAE) show wider variation.
- **Workload Tier (`n=22–57`)**: High workload (`>= 0.70`, `n=41`) shows slightly elevated MAE (`4.4587` min vs `3.6395` min for `< 0.40`) and mild underprediction bias (`+0.4594` min).
- **Test-Split Subgroup Caveat**: Within individual subgroups of the `30`-row Test set (for instance specific `(scenario, process)` cells with `n < 5`), [error_analysis.py](file:///C:/Users/tharu/OneDrive/Documents/Amg%20demo/src/ml/evaluation/error_analysis.py) explicitly flags `reliable = False` so no conclusions are drawn from tiny slices.
