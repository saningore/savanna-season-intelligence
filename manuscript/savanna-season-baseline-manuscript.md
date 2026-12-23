# A reproducible climate baseline for rainy-season onset and dry-spell risk in six northern Ghana communities

Samuel Amidini Aningore

Savannah Futures Institute

ORCID: 0009-0002-5511-7612

Corresponding author: samuelamidini@gmail.com

## Abstract

Farm planning in northern Ghana depends on rainy-season timing and dry spells, but those decisions need a scored climate baseline before community indicators are added. This article reports that baseline for Nakpanzoo, Yapalsi, Gbulung, Gushie, Diare, and Nabogu. Daily CHIRPS, ERA5, and NASA POWER records from 1991 to 2025 form 76,704 community-days. Onset, next-day rain, 10-day dry-spell risk, and growing-season dry-spell risk were labelled from CHIRPS rules. Models were trained on 1991–2015. Thresholds were chosen on 2016–2017. The model family was chosen on 2018–2019. Test scores use 2020–2025 only. Uncertainty uses a community-year block bootstrap. The selected dry-spell logistic model reached a Hanssen–Kuipers score of 0.738 (interval 0.703 to 0.771), with a paired gain of 0.023 over monthly climatology. That gain is an operating-point result. The same model has ROC AUC 0.923 against climatology's 0.925, and a Brier skill score of 0.051 relative to monthly climatology. Next-day rain and onset also had paired Hanssen–Kuipers gains whose intervals excluded zero. The next-day Brier score was worse than climatology. Growing-season dry-spell risk did not improve on climatology. A later-season community comparison does not show a hybrid improvement over the scientific forecast. The scores are a retrospective climate baseline. They are not a planting advisory.

**Keywords.** northern Ghana; savanna; CHIRPS; dry spell; rainy-season onset; forecast verification; machine learning

## 1. Introduction

Rainfall timing shapes planting and the risk of crop loss in northern Ghana. A 2025 study combined scientific forecasts, farmer forecasts, and ecological indicators to predict rain or no rain in this region [1]. That result is a rain label. It is not a year-blocked baseline for onset or multi-day dry spells.

This article asks two questions.

1. On held-out years, does a climate-only model improve Hanssen–Kuipers skill over monthly climatology for next-day rain, 10-day dry-spell risk, onset within 14 days, and growing-season dry-spell risk?
2. On the published late-season community records, does a hybrid model improve same-day rain skill over the scientific forecast?

The first question is the claim. The second is an exploratory check. It does not show an improvement. The article does not recommend a planting date.

## 2. Related work

Sutanto and colleagues reported a hybrid Hanssen–Kuipers score of 0.79 for rain or no rain, using leave-one-out scoring on pooled days [1]. The data were released under CC BY-NC 4.0 [2]. Days from one rainy season are not independent, so this article uses later-season and later-year tests. The published 0.79 score is not a like-for-like target.

Onset, cessation, and growing-season length in Ghana have been mapped from gauges and from CHIRPS. Savannah onset is later than forest and coastal onset, and northern Ghana has a unimodal season tied to the West African monsoon [3–5]. Farmers in northern Ghana also use traditional indicators for onset, and CHIRPS does not always match those local dates [4]. The labels in this article are CHIRPS rules. They are not farmer-reported onset dates.

CHIRPS is the rainfall product used for the climate labels [6]. ERA5 supplies weather and soil-moisture covariates [7]. NASA POWER is an independent public weather archive [8].

## 3. Data

### 3.1 Communities

Coordinates come from the published meteoblue geometries (table 1). The six points span about 43 km, from Gbulung to Diare.

**Table 1.** Community coordinates in decimal degrees.

| Community | Latitude | Longitude |
| --- | --- | --- |
| Nakpanzoo | 9.76 | -0.79 |
| Yapalsi | 9.72 | -0.76 |
| Gbulung | 9.51 | -1.02 |
| Gushie | 9.81 | -0.86 |
| Diare | 9.87 | -0.87 |
| Nabogu | 9.74 | -0.82 |

### 3.2 Climate records

CHIRPS daily rainfall was downloaded with AgERA5 weather from the Wageningen point API for each community, 1 January 1991 to 31 December 2025. ERA5 daily precipitation, temperature, reference evapotranspiration, radiation, wind, and soil moisture came from the Open-Meteo historical archive [9], requested with timezone Africa/Accra. NASA POWER supplied daily precipitation, temperature, humidity, soil wetness, and radiation [8]. CHIRPS and NASA POWER dates were used as published daily values. The project did not rebuild those daily totals from hourly records.

All of these downloads were stored on 22 December 2026. The NASA POWER files record POWER Daily API version v2.10.6. The Wageningen and Open-Meteo files do not record a separate product-version string. Labels use the CHIRPS millimetre series from the Wageningen point API. CHIRPS has been compared with gauges in Ghana, and local errors remain possible [10].

The climate table has 76,704 community-days. CHIRPS rainfall labels every climate task. A climate dry day has CHIRPS rainfall below 1 mm. AgERA5 fields were stored with the download and were not used as model features. Mean CHIRPS rainfall peaks in September (figure 1).

The six communities sit on six distinct CHIRPS 0.05° cells (table 2). Open-Meteo returned two ERA5 grid points. Nakpanzoo, Yapalsi, Gushie, Diare, and Nabogu share 9.75°N, 0.75°W. Gbulung is on 9.50°N, 1.00°W. ERA5 precipitation is identical on the five shared-cell communities. The six community series are therefore not six independent ERA5 records.

**Table 2.** CHIRPS 0.05° cells and ERA5 points returned by Open-Meteo.

| Community | CHIRPS latitude | CHIRPS longitude | ERA5 latitude | ERA5 longitude |
| --- | --- | --- | --- | --- |
| Nakpanzoo | 9.775 | -0.775 | 9.75 | -0.75 |
| Yapalsi | 9.725 | -0.775 | 9.75 | -0.75 |
| Gbulung | 9.525 | -1.025 | 9.50 | -1.00 |
| Gushie | 9.825 | -0.875 | 9.75 | -0.75 |
| Diare | 9.875 | -0.875 | 9.75 | -0.75 |
| Nabogu | 9.725 | -0.825 | 9.75 | -0.75 |

![Figure 1. Mean daily CHIRPS rainfall by calendar month across the six communities, 1991–2025.](figures/monthly_chirps_climatology.png)

**Figure 1.** Mean daily CHIRPS rainfall by calendar month across the six communities, 1991–2025.

These products are retrospective. CHIRPS final, ERA5 reanalysis, and NASA POWER are not same-day operational feeds. The scores describe a retrospective baseline.

### 3.3 Published community records

The comparison uses farmer rain, farmer forecasts, meteoblue rain amount and probability, and ecological indicators already released by Sutanto and Bosdijk [2]. No new Indigenous observations were collected. The table has 108 indicator days: 92 in August–October 2020 and 16 in 2022. Names and phone numbers were not used.

The 2020 indicator file has one row per date and does not name a community. The 92 dates stay as 92 rows. Each 2020 date is matched to farmer rain, the farmer forecast, and the meteoblue amount on that same date. Climate covariates for those dates are the mean of the Nakpanzoo and Yapalsi climate series. The same date is not entered once per community, so the 2020 rows are not duplicate independent days.

A community rain day is farmer rain greater than 0 mm. The scientific rain rule is meteoblue amount of at least 1 mm and, when probability is present, probability of at least 60%. Probability is missing on all 92 days of 2020, so the 2020 rule uses amount only. The 0 mm label and the 1 mm forecast threshold are not the same event definition.

### 3.4 Records not used as labels

The published indicators cover the late rainy season. They do not include March–July onset indicators or planting dates. Onset and growing-season labels in this article are CHIRPS rules.

## 4. Labels

**Table 3.** Tasks, positive labels, and information allowed at issue time.

| Task | Positive label | Information allowed |
| --- | --- | --- |
| Next-day rain | CHIRPS rain of at least 1 mm on day t+1 | Climate through day t |
| Dry spell ahead | At least 5 CHIRPS dry days in the next 10 days | Climate through day t |
| Onset within 14 days | CHIRPS onset is 0 to 14 days ahead | March–June, and only before onset |
| Growing-season dry-spell risk | A growing-season day with a dry spell ahead | Climate through day t |
| Same-day community rain | Farmer rain greater than 0 mm | Same-day indicators, farmer forecast, and scientific forecast |

Onset is the first day after 1 March that starts a 3-day window with at least 20 mm of CHIRPS rain, if no run of 7 consecutive CHIRPS dry days follows in the next 30 days. A CHIRPS dry day is rainfall below 1 mm. The search ends on 15 July. Cessation is the first day on or after 1 September that starts 15 consecutive dry days. The growing season runs from onset up to, and not including, cessation.

Growing-season dry-spell risk uses the same dry-spell label as the 10-day dry-spell task, restricted to growing-season days. The horizon is the next 10 days. It is not a farmer replanting record.

All 210 community-seasons from 1991 to 2025 produced both an onset date and a cessation date. Median CHIRPS onset day of year is 107.5, about 17 April. Median cessation day of year is 306. These are rule dates (figure 2).

![Figure 2. CHIRPS onset day of year, 1991–2025.](figures/onset_day_of_year.png)

**Figure 2.** Distribution of CHIRPS-rule onset day of year for 210 community-seasons, 1991–2025.

**Table 4.** Why the held-out test samples are smaller than the 13,152 climate test days.

| Task | Test rows | Test prevalence | Reason rows leave the test calendar |
| --- | --- | --- | --- |
| Next-day rain | 13,146 | 0.380 | The last day of 2025 has no next-day label, one day in each community |
| Dry spell ahead | 13,092 | 0.474 | The last 10 days of 2025 have no complete 10-day window |
| Onset within 14 days | 1,732 | 0.291 | Only March–June days before the CHIRPS onset date |
| Growing-season dry-spell risk | 7,223 | 0.174 | Only growing-season days with a complete dry-spell label |

The six communities contribute 36 community-years in 2020–2025. Those 36 blocks are the bootstrap units for the climate scores.

## 5. Methods

### 5.1 Features

Climate features use only days before the target day:

- CHIRPS rain on the previous day, and CHIRPS totals over the previous 3, 7, and 14 days
- ERA5 rain on the previous day and over the previous 7 days
- NASA POWER rain on the previous day and over the previous 7 days
- ERA5 soil moisture at 0–7 cm and 7–28 cm on the previous day
- NASA POWER root-zone wetness on the previous day
- ERA5 maximum temperature on the previous day
- the CHIRPS dry streak on the previous day
- sine and cosine of day of year, and calendar month

The previous-day dry streak is correlated with the later dry-spell label, but it uses only rain already observed. The dry-spell label uses the following 10 days. No feature uses the target window.

Community lags use the previous calendar day in the same community series. A lag is missing when that calendar day is absent. Next-day community rain requires the next calendar day.

### 5.2 Models

Persistence and monthly climatology are the climate baselines. Next-day persistence uses CHIRPS rain of at least 1 mm on the previous day. The other climate persistence rules use a previous dry streak of at least 3 days. Persistence has no fitted threshold. Climatology is the training mean of the target for each community and month. Its threshold is chosen on 2016–2017.

Learned models are logistic regression and random forest. Hyperparameters were fixed before scoring and were not searched. Logistic regression uses standardised features, balanced class weights, and at most 2,000 iterations. The random forest uses 400 trees, maximum depth 6, minimum leaf size 3, and balanced subsample weights. The seed is 42. Missing values are filled with the training median.

Climate probabilities are calibrated inside the training years with `CalibratedClassifierCV` and 3-fold `GroupKFold`. The groups are community-year, so days from one community-season do not fall into both a calibration fit and its held-out fold. Isotonic regression is used when both classes have at least 12 training cases [11]. Otherwise Platt scaling is used [12]. If a class has fewer than 3 cases, the uncalibrated model is kept.

After calibration, the threshold is the value from 0.20 to 0.80, in 25 steps, that maximises Hanssen–Kuipers score on 2016–2017. The model family reported for each task is the family with the higher Hanssen–Kuipers score on 2018–2019, after that threshold has been applied. Test years were not used for either choice. A sensitivity analysis repeats the threshold search on 0.02 to 0.98, in 49 steps, without changing the training, selection, or test years.

The community comparison fits each feature set with the same logistic regression and the same random forest: scientific fields only, indicator and farmer-forecast fields only, and the hybrid set. Community calibration uses time-ordered folds. August 2020 has 31 same-day rows. Of those, 23 rows fit the model and 8 rows choose the threshold. September–October 2020 supplies the 61 test days. A separate check trains on 2020 and tests on 16 days in 2022.

The analysis used Python with scikit-learn 1.9.0, pandas 3.0.5, NumPy 2.4.6, and Matplotlib 3.11.1.

### 5.3 Validation

Climate training uses 1991–2015. Threshold selection uses 2016–2017. Model-family selection uses 2018–2019. Testing uses 2020–2025. Test years are scored once for the reported tables.

The September–October 2020 community test is a later-season holdout inside the same rainy season. It is not a year block.

### 5.4 Metrics

Hanssen–Kuipers score is hit rate minus false-alarm rate [13]. Brier score, ROC AUC, hit rate, false-alarm rate, prevalence, and accuracy are also reported [14]. Brier skill score is 1 minus the model Brier score divided by the monthly-climatology Brier score [15]. A positive Brier skill score means the probabilities are better than monthly climatology. Climate intervals resample the 36 community-year blocks, with 400 draws and seed 42 [16]. Community intervals resample date blocks. The main community table uses 7-day blocks. That split gives 9 blocks on the 61-day test. Sensitivity uses 14-day blocks (5 blocks) and 21-day blocks (3 blocks).

Paired differences compare the selected climate model with monthly climatology on the same test rows. Delta HK is the model Hanssen–Kuipers score minus the climatology score. Delta Brier is Brier(climatology) minus Brier(model). A positive value favours the model.

## 6. Results

Scores come from `reports/tables/climate_results.csv`, `reports/tables/climate_paired_vs_climatology.csv`, `reports/tables/climate_model_selection.csv`, `reports/tables/hybrid_results.csv`, and `reports/tables/climate_threshold_sensitivity_results.csv`.

### 6.1 Climate baseline

Table 5 reports both learned models and both baselines. The model named in the text for each task is the model selected on 2018–2019. Figure 3 shows the same test scores. Figure 4 shows reliability of the selected dry-spell model. Table 6 reports the paired differences. Table 7 reports the selection scores and thresholds.

**Table 5.** Held-out climate scores for 2020–2025. Intervals are community-year block-bootstrap 95% intervals for the Hanssen–Kuipers score. In-season dry spell is growing-season dry-spell risk.

| Task | Model | n | Prev. | HK | HK interval | Hit | FAR | Brier | ROC AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dry spell | Logistic, selected | 13,092 | 0.474 | 0.738 | 0.703 to 0.771 | 0.840 | 0.102 | 0.099 | 0.923 |
| Dry spell | Random forest | 13,092 | 0.474 | 0.734 | 0.699 to 0.765 | 0.874 | 0.140 | 0.098 | 0.929 |
| Dry spell | Climatology | 13,092 | 0.474 | 0.715 | 0.678 to 0.748 | 0.873 | 0.158 | 0.104 | 0.925 |
| Dry spell | Persistence | 13,092 | 0.474 | 0.594 | 0.566 to 0.620 | 0.749 | 0.155 | 0.200 | 0.797 |
| Next-day rain | Logistic, selected | 13,146 | 0.380 | 0.535 | 0.512 to 0.557 | 0.825 | 0.289 | 0.168 | 0.840 |
| Next-day rain | Random forest | 13,146 | 0.380 | 0.558 | 0.535 to 0.579 | 0.855 | 0.297 | 0.159 | 0.848 |
| Next-day rain | Climatology | 13,146 | 0.380 | 0.500 | 0.472 to 0.523 | 0.729 | 0.229 | 0.163 | 0.829 |
| Next-day rain | Persistence | 13,146 | 0.380 | 0.392 | 0.370 to 0.415 | 0.623 | 0.231 | 0.286 | 0.696 |
| Onset 14 days | Random forest, selected | 1,732 | 0.291 | 0.585 | 0.503 to 0.652 | 0.798 | 0.213 | 0.155 | 0.850 |
| Onset 14 days | Logistic | 1,732 | 0.291 | 0.223 | 0.126 to 0.330 | 0.258 | 0.035 | 0.169 | 0.856 |
| Onset 14 days | Climatology | 1,732 | 0.291 | 0.418 | 0.339 to 0.509 | 0.657 | 0.239 | 0.176 | 0.707 |
| Onset 14 days | Persistence | 1,732 | 0.291 | -0.168 | -0.236 to -0.086 | 0.333 | 0.502 | 0.550 | 0.416 |
| In-season dry spell | Logistic, selected | 7,223 | 0.174 | 0.442 | 0.367 to 0.523 | 0.541 | 0.098 | 0.175 | 0.749 |
| In-season dry spell | Random forest | 7,223 | 0.174 | 0.457 | 0.379 to 0.547 | 0.507 | 0.050 | 0.156 | 0.789 |
| In-season dry spell | Climatology | 7,223 | 0.174 | 0.447 | 0.362 to 0.529 | 0.542 | 0.095 | 0.115 | 0.785 |
| In-season dry spell | Persistence | 7,223 | 0.174 | 0.192 | 0.150 to 0.238 | 0.294 | 0.102 | 0.208 | 0.596 |

![Figure 3. Climate-only Hanssen–Kuipers scores on held-out years 2020–2025.](figures/climate_hk_comparison.png)

**Figure 3.** Hanssen–Kuipers scores of logistic regression, random forest, monthly climatology, and persistence on held-out years 2020–2025.

![Figure 4. Reliability of the selected dry-spell logistic model.](figures/reliability_climate_dryspell.png)

**Figure 4.** Reliability of the selected logistic model for dry-spell risk on held-out years 2020–2025 (n = 13,092).

**Table 6.** Paired community-year block-bootstrap differences between the selected model and monthly climatology. Delta HK is model HK minus climatology HK. Delta Brier is Brier(climatology) minus Brier(model). Positive values favour the model.

| Task | Selected model | Delta HK | Delta HK interval | Delta Brier | Delta Brier interval |
| --- | --- | --- | --- | --- | --- |
| Dry spell ahead | Logistic | 0.023 | 0.009 to 0.039 | 0.005 | 0.002 to 0.008 |
| Next-day rain | Logistic | 0.036 | 0.023 to 0.047 | -0.005 | -0.007 to -0.003 |
| Onset within 14 days | Random forest | 0.167 | 0.077 to 0.248 | 0.021 | 0.003 to 0.045 |
| Growing-season dry-spell risk | Logistic | -0.005 | -0.036 to 0.024 | -0.060 | -0.073 to -0.047 |

**Table 7.** Thresholds chosen on 2016–2017 and Hanssen–Kuipers scores on the 2018–2019 selection years. The selected family is the family with the higher selection-year score.

| Task | Logistic threshold | Random forest threshold | Logistic selection HK | Random forest selection HK | Selected model |
| --- | --- | --- | --- | --- | --- |
| Dry spell ahead | 0.475 | 0.325 | 0.792 | 0.779 | Logistic |
| Next-day rain | 0.525 | 0.500 | 0.636 | 0.623 | Logistic |
| Onset within 14 days | 0.800 | 0.525 | 0.354 | 0.636 | Random forest |
| Growing-season dry-spell risk | 0.575 | 0.500 | 0.530 | 0.508 | Logistic |

The dry-spell Hanssen–Kuipers gain is an operating-point result. The selected logistic model scores 0.738, and the paired Hanssen–Kuipers gain over climatology is 0.023. The paired Brier gain is also positive, and the Brier skill score relative to monthly climatology is 0.051. ROC AUC does not improve: the selected logistic model scores 0.923, against 0.925 for climatology. The higher Hanssen–Kuipers score comes from a lower false-alarm rate at the chosen threshold, 0.102 against 0.158, not from better ranking of the probabilities.

Next-day rain has a paired Hanssen–Kuipers gain of 0.036. Its paired Brier difference is negative: the selected logistic Brier score is higher than the climatology Brier score, and the Brier skill score is -0.032. ROC AUC is slightly higher than climatology, 0.840 against 0.829. The random forest scored higher on the next-day test years, but the 2018–2019 selection score was higher for logistic regression.

Onset selection chose the random forest. That model scores 0.585 on the test years, and the paired Hanssen–Kuipers gain is 0.167. ROC AUC is 0.850 against 0.707 for climatology, and the Brier skill score is 0.118. The onset logistic threshold sat on the upper edge of the search range, at 0.80. The onset climatology threshold sat on the lower edge, at 0.20.

Growing-season dry-spell risk does not improve on climatology. The selected logistic model has a paired Hanssen–Kuipers difference of -0.005, ROC AUC 0.749 against 0.785, and a Brier skill score of -0.521. The growing-season climatology threshold also sat on the 0.20 boundary.

The next-day random forest and the growing-season random forest scored slightly higher on the test years than the selected models. Those test scores were not used to choose the reported model. The selection-year Hanssen–Kuipers differences were small: 0.636 against 0.623 for next-day rain, and 0.530 against 0.508 for growing-season dry-spell risk. A two-year selection window can reverse a close choice.

### 6.2 Community comparison

The community comparison is exploratory. August 2020 contributes 23 fitting days and 8 threshold days. The later-season test has 61 days and 9 seven-day blocks. On that test, the scientific rule scores 0.562. The hybrid random forest scores 0.482, and the hybrid logistic model scores 0.371. Neither hybrid model exceeds the scientific rule (table 8, figure 5).

**Table 8.** Same-day rain on 61 September–October 2020 days. Prevalence is 0.344. The 7-day split has 9 blocks. These intervals are unstable because the block count is small. In every row, hit rate minus false-alarm rate equals the Hanssen–Kuipers score.

| Model | HK | 7-day HK interval | Hit rate | False-alarm rate | Brier |
| --- | --- | --- | --- | --- | --- |
| Scientific rule | 0.562 | 0.329 to 0.830 | 0.762 | 0.200 | 0.213 |
| Farmer forecast | 0.537 | 0.352 to 0.767 | 0.762 | 0.225 | 0.230 |
| Scientific logistic | 0.485 | 0.202 to 0.843 | 0.810 | 0.325 | 0.177 |
| Hybrid random forest | 0.482 | 0.263 to 0.728 | 0.857 | 0.375 | 0.161 |
| Scientific random forest | 0.435 | 0.159 to 0.806 | 0.810 | 0.375 | 0.175 |
| Indicator random forest | 0.394 | 0.099 to 0.755 | 0.619 | 0.225 | 0.186 |
| Hybrid logistic | 0.371 | 0.021 to 0.769 | 0.571 | 0.200 | 0.212 |
| Indicator logistic | 0.276 | -0.098 to 0.706 | 0.476 | 0.200 | 0.237 |

![Figure 5. Same-day rain scores on the September–October 2020 test.](figures/hybrid_hk_comparison.png)

**Figure 5.** Same-day rain Hanssen–Kuipers scores after training on August 2020 and testing on September–October 2020. The hybrid models do not exceed the scientific rule.

Block-length sensitivity does not change that ordering for the point scores. With 14-day blocks the scientific-rule interval is 0.248 to 0.787. With 21-day blocks it is 0.245 to 0.704, from only 3 blocks. The 2022 test has 16 same-day rows. The scientific logistic and scientific random forest each scored 0.900, and the hybrid random forest scored 0.167. Sixteen days are too few for a skill claim, so no bootstrap interval is reported for 2022.

### 6.3 Threshold-range sensitivity

The primary thresholds were chosen on 0.20 to 0.80. A sensitivity analysis repeated the same fits and the same 2018–2019 family rule with thresholds searched on 0.02 to 0.98. The selected family did not change for any task (table 9). Dry-spell, next-day, and onset paired Hanssen–Kuipers gains remained positive: 0.024, 0.038, and 0.169. Growing-season dry-spell risk remained negative, with paired delta HK -0.023.

The onset climatology threshold moved from 0.20 to 0.18, and the onset climatology Hanssen–Kuipers score stayed 0.418. The growing-season climatology threshold moved from 0.20 to 0.14, and the climatology Hanssen–Kuipers score rose from 0.447 to 0.456. The onset logistic threshold stayed at 0.80, which is inside the wider range. The largest claimed gain, the onset comparison, is therefore not an artefact of the old 0.20 floor. The growing-season comparison remains a failure after the climatology threshold is allowed below 0.20.

**Table 9.** Threshold-range sensitivity on held-out years 2020–2025. Thresholds were rechosen on 0.02 to 0.98. Probabilities, and therefore Brier score and ROC AUC, are unchanged from table 5.

| Task | Selected model | Climatology threshold | Model threshold | Model HK | Delta HK | Delta HK interval |
| --- | --- | --- | --- | --- | --- | --- |
| Dry spell ahead | Logistic | 0.280 | 0.460 | 0.739 | 0.024 | 0.009 to 0.041 |
| Next-day rain | Logistic | 0.540 | 0.520 | 0.538 | 0.038 | 0.025 to 0.050 |
| Onset within 14 days | Random forest | 0.180 | 0.520 | 0.587 | 0.169 | 0.076 to 0.249 |
| Growing-season dry-spell risk | Logistic | 0.140 | 0.560 | 0.433 | -0.023 | -0.059 to 0.009 |

## 7. Discussion

Growing-season dry-spell risk does not improve on climatology. Public climate records support a dry-spell operating-point baseline and an onset baseline for these six communities. The dry-spell Hanssen–Kuipers gain over monthly climatology is small, and it is not a gain in ROC AUC. The selected dry-spell logistic model ranks events slightly worse than monthly climatology, while its Brier skill score is only 0.051. The onset gain is larger, and it appears only after the model family is chosen on 2018–2019 rather than on the test years. Next-day rain improves the Hanssen–Kuipers score and does not improve the Brier score.

The community comparison remains a negative check. The training sample is 23 days, the threshold sample is 8 days, and the test is later in the same season. Under a matched logistic and random-forest comparison, the hybrid models do not beat the scientific rule.

A different conclusion would require a different held-out result. If the growing-season random forest had been selected, its test Hanssen–Kuipers score would still be 0.457, close to the climatology score of 0.447. If the next-day random forest had been selected, the Hanssen–Kuipers score would be higher, and the Brier comparison would still need to be reported separately. The present claim follows the pre-specified selection rule.

The six communities share two ERA5 grid points. Five of the six ERA5 precipitation series are identical. The climate baseline is therefore a six-community CHIRPS comparison with a much coarser ERA5 covariate field. That spatial pooling does not create extra independent ERA5 information.

The wider threshold search does not reverse the primary ranking. The onset gain remains about 0.17, and growing-season dry-spell risk still does not beat climatology.

## 8. Limits

1. Labels are CHIRPS rules, not farmer-reported onset or planting dates.
2. Local gauges can disagree with CHIRPS on individual days.
3. The climate products are retrospective and have publication latency.
4. The onset logistic threshold, the onset climatology threshold, and the growing-season climatology threshold sat on the edge of the 0.20 to 0.80 search range. A 0.02 to 0.98 sensitivity moved the two climatology thresholds off that floor and left the onset logistic threshold at 0.80.
5. Model-family selection uses only 2018–2019. A close selection score can reverse on the test years.
6. The community tests are small. The 61-day test has 9 seven-day blocks. The 2022 test has 16 days.
7. The community rain label and the scientific amount threshold differ.
8. Scores apply to these six communities and these years.
9. No new fieldwork, ethics approval, or CARE agreement is claimed.
10. The scores are not a planting advisory.
11. Five of the six communities share one ERA5 grid point, so the ERA5 covariates are not six independent series.

## 9. Conclusion

For these six northern Ghana communities, a year-blocked climate model improves 10-day dry-spell Hanssen–Kuipers skill over monthly climatology, with a paired gain of 0.023. That dry-spell gain is an operating-point result: ROC AUC is 0.923 against climatology's 0.925, and the Brier skill score is 0.051. Next-day rain and onset within 14 days also show paired Hanssen–Kuipers gains whose intervals exclude zero. The next-day Brier score is worse than climatology. Growing-season dry-spell risk does not show a Hanssen–Kuipers gain. The published late-season records do not show a hybrid improvement over the scientific rule. These results are a retrospective baseline, not a planting advisory.

## 10. Data and code availability

CHIRPS is described by Funk et al. [6]. The point series used here came from the Wageningen AgERA5 and CHIRPS API. ERA5 is described by Hersbach et al. [7] and was downloaded through the Open-Meteo historical archive [9]. NASA POWER records came from the POWER Daily API, version v2.10.6, and were obtained from the NASA Langley Research Center POWER project [8]. AgERA5 is the Copernicus dataset described by Boogaard et al. [17]; those fields were stored and were not used as model features. Community records are Sutanto and Bosdijk [2], DOI 10.4121/e9746810-a395-4e23-bccd-c4cd7d0e4459.v2, CC BY-NC 4.0. The raw archive contains names and phone numbers. Those fields are not in the processed tables and must not be republished.

The commands that rebuild the scores are `python scripts/download_all.py` and `python scripts/run_pipeline.py`. The threshold-range sensitivity is rebuilt with `python scripts/run_threshold_sensitivity.py`. Analysis code is released under the MIT licence at https://github.com/saningore/savanna-season-intelligence and archived at DOI 10.5281/zenodo.25562536 for release `v1.0.3`. The DOI for all versions is 10.5281/zenodo.25561903. Community data remain under CC BY-NC 4.0 and are not relicensed. The author's ORCID is 0009-0002-5511-7612.

## 11. Ethics statement

This article uses public climate archives and previously published community records. It reports no new interviews, indicator collection, or household data. Any later collection needs ethics approval, community consent, and a CARE agreement. Those approvals are not claimed here.

## 12. Author contributions, funding, and competing interests

Author contributions: Samuel Amidini Aningore designed the study, assembled the data, implemented the analysis, and wrote the manuscript. The project names no other contributor.

Funding: This work received no external funding.

Competing interests: The author declares no competing interests.

## Appendix A. Reproducibility checklist

- Config file: `config/experiment.yaml`
- Download command: `python scripts/download_all.py`
- Score command: `python scripts/run_pipeline.py`
- Threshold sensitivity command: `python scripts/run_threshold_sensitivity.py`
- Package versions: scikit-learn 1.9.0, pandas 3.0.5, NumPy 2.4.6, Matplotlib 3.11.1
- Seed: 42
- Score tables: `reports/tables/`
- Code licence: MIT
- ORCID: 0009-0002-5511-7612
- Public repository: https://github.com/saningore/savanna-season-intelligence
- Archive DOI: 10.5281/zenodo.25562536
- All-versions DOI: 10.5281/zenodo.25561903

## References

[1] Sutanto S J, Bosdijk J, Benedict I, Moene A, Milosevic D, Ludwig F and Paparrizos S 2025 Next-generation hybrid precipitation forecasts that integrate Indigenous knowledge *Environ. Res. Lett.* **20** 074072 (doi: 10.1088/1748-9326/ade4e2)

[2] Sutanto S J and Bosdijk J 2025 Data and script used in the paper: Next-generation hybrid precipitation forecasts that integrate indigenous knowledge using machine learning 4TU.ResearchData (doi: 10.4121/e9746810-a395-4e23-bccd-c4cd7d0e4459.v2)

[3] Amekudzi L K, Yamba E I, Preko K, Asare E O, Aryee J, Baidu M and Codjoe S N A 2015 Variabilities in rainfall onset, cessation and length of rainy season for the various agro-ecological zones of Ghana *Climate* **3** 416–34 (doi: 10.3390/cli3020416)

[4] Atiah W A, Muthoni F K, Kotu B, Kizito F and Amekudzi L K 2021 Trends of rainfall onset, cessation, and length of growing season in northern Ghana: comparing the rain gauge, satellite, and farmer's perceptions *Atmosphere* **12** 1674 (doi: 10.3390/atmos12121674)

[5] Sultan B and Janicot S 2003 The West African monsoon dynamics. Part II: the preonset and the onset of the summer monsoon *J. Clim.* **16** 3407–27 (doi: 10.1175/1520-0442(2003)016<3407:TWAMDP>2.0.CO;2)

[6] Funk C, Peterson P, Landsfeld M, Pedreros D, Verdin J, Shukla S, Husak G, Rowland J, Harrison L, Hoell A and Michaelsen J 2015 The climate hazards infrared precipitation with stations—a new environmental record for monitoring extremes *Sci. Data* **2** 150066 (doi: 10.1038/sdata.2015.66)

[7] Hersbach H, Bell B, Berrisford P et al 2020 The ERA5 global reanalysis *Q. J. R. Meteorol. Soc.* **146** 1999–2049 (doi: 10.1002/qj.3803)

[8] NASA Langley Research Center 2026 The POWER Project daily API v2.10.6 https://power.larc.nasa.gov/

[9] Zippenfenig P 2023 Open-Meteo.com Weather API Zenodo (doi: 10.5281/zenodo.7970649)

[10] Atiah W A, Amekudzi L K, Aryee J N A, Preko K and Danuor S K 2020 Validation of satellite and merged rainfall data over Ghana, West Africa *Atmosphere* **11** 859 (doi: 10.3390/atmos11080859)

[11] Niculescu-Mizil A and Caruana R 2005 Predicting good probabilities with supervised learning *Proc. 22nd Int. Conf. on Machine Learning* 625–32 (doi: 10.1145/1102351.1102430)

[12] Platt J 1999 Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods *Advances in Large Margin Classifiers* ed A Smola, P Bartlett, B Schölkopf and D Schuurmans (MIT Press) pp 61–74

[13] Hanssen A W and Kuipers W J A 1965 On the relationship between the frequency of rain and various meteorological parameters *Meded. Verh.* **81** 2–15

[14] Brier G W 1950 Verification of forecasts expressed in terms of probability *Mon. Weather Rev.* **78** 1–3 (doi: 10.1175/1520-0493(1950)078<0001:VOFEIT>2.0.CO;2)

[15] Wilks D S 2011 *Statistical Methods in the Atmospheric Sciences* 3rd edn (Academic Press)

[16] Künsch H R 1989 The jackknife and the bootstrap for general stationary observations *Ann. Stat.* **17** 1217–41 (doi: 10.1214/aos/1176347265)

[17] Boogaard H, Schubert J, De Wit A, Lazebnik J, Hutjes R and Van der Grijn G 2020 Agrometeorological indicators from 1979 to present derived from reanalysis Copernicus Climate Change Service Climate Data Store (doi: 10.24381/cds.6c68c9bb)
