# Results

These numbers come from the pipeline run on 22 December 2026 and the threshold-range sensitivity run on 23 December 2026. They are research results, not a published paper and not farm advice.

## Data that entered the models

| Table | Rows | Coverage |
| --- | --- | --- |
| Climate panel | 76,704 community-days | Six communities, 1991-01-01 to 2025-12-31 |
| Hybrid community table | 108 days | 92 days in 2020, 16 days in 2022 |
| Season calendar | 210 community-seasons | Every community-year produced an onset and a cessation date |

Held-out climate test rows are 13,146 for next-day rain, 13,092 for dry-spell risk, 1,732 for onset within 14 days, and 7,223 for growing-season dry-spell risk.

The six communities occupy six CHIRPS 0.05° cells and two ERA5 points. Five communities share the ERA5 point 9.75°N, 0.75°W.

## Climate-only models, held-out years 2020-2025

Thresholds were chosen on 2016-2017. The reported model is the family with the higher Hanssen–Kuipers score on 2018-2019. Intervals resample 36 community-year blocks.

| Task | Selected model | Test HK | HK 95% interval | Paired HK gain over climatology | Paired interval | Paired Brier gain | ROC AUC vs climatology | Brier skill vs climatology |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dry spell in the next 10 days | Logistic regression | 0.738 | 0.703 to 0.771 | 0.023 | 0.009 to 0.039 | 0.005 | 0.923 vs 0.925 | 0.051 |
| Rain tomorrow | Logistic regression | 0.535 | 0.512 to 0.557 | 0.036 | 0.023 to 0.047 | -0.005 | 0.840 vs 0.829 | -0.032 |
| Onset within 14 days | Random forest | 0.585 | 0.503 to 0.652 | 0.167 | 0.077 to 0.248 | 0.021 | 0.850 vs 0.707 | 0.118 |
| Growing-season dry-spell risk | Logistic regression | 0.442 | 0.367 to 0.523 | -0.005 | -0.036 to 0.024 | -0.060 | 0.749 vs 0.785 | -0.521 |

Positive paired Brier gain means the model Brier score is lower than climatology. Next-day rain and growing-season dry-spell risk have negative paired Brier gains. The dry-spell Hanssen–Kuipers gain is an operating-point result: ROC AUC is slightly lower than climatology.

A 0.02-0.98 threshold sensitivity kept the same selected families. Paired HK gains were 0.024, 0.038, 0.169, and -0.023.

## Community comparison

On the September-October 2020 same-day test, the scientific rule scored HK 0.562. The hybrid random forest scored 0.482. The hybrid comparison does not show an improvement. The 7-day split has 9 blocks. The 2022 test has 16 days and is too small for a skill claim. Indicator logistic HK is 0.276, equal to hit rate 0.476 minus false-alarm rate 0.200.

## Files

- Climate scores: `reports/tables/climate_results.csv`
- Paired climate differences: `reports/tables/climate_paired_vs_climatology.csv`
- Model selection: `reports/tables/climate_model_selection.csv`
- Threshold sensitivity: `reports/tables/climate_threshold_sensitivity_results.csv`
- Grid cells: `reports/tables/grid_cells.csv`
- Hybrid scores: `reports/tables/hybrid_results.csv`
- Community block sensitivity: `reports/tables/community_block_sensitivity.csv`
- Figures: `reports/figures/`
