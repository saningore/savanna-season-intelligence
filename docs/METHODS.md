# Methods

## Research question

Can a year-blocked climate model improve Hanssen–Kuipers skill over monthly climatology for next-day rain, 10-day dry-spell risk, onset within 14 days, and growing-season dry-spell risk in six northern Ghana communities? A separate late-season community comparison asks whether a hybrid model improves same-day rain skill over the scientific forecast. That comparison is exploratory.

## Targets

| Task | Label | Information allowed at issue time |
| --- | --- | --- |
| Same-day rain | Farmer rain > 0 mm | Same-day indicators, farmer forecast, and scientific forecast |
| Next-day rain | CHIRPS rain of at least 1 mm on day t+1 | Climate through day t |
| Dry spell ahead | At least 5 CHIRPS dry days in the next 10 days | Climate through day t |
| Onset within 14 days | CHIRPS onset date is 0–14 days ahead | Climate through day t, March–June, before onset |
| Growing-season dry-spell risk | Growing-season day with a dry spell ahead | Climate through day t |

A climate dry day is CHIRPS rainfall below 1 mm. A community rain day is farmer rain greater than 0 mm.

## Season rules

Onset is the first day after 1 March that starts a 3-day window with at least 20 mm of CHIRPS rain, if no run of 7 consecutive CHIRPS dry days occurs in the following 30 days. Search stops on 15 July.

Cessation is the first day on or after 1 September that starts 15 consecutive dry days.

Every one of the 210 community-seasons from 1991 to 2025 produced both an onset date and a cessation date under these rules.

## Splits

Climate models train on 1991–2015. The decision threshold is chosen on 2016–2017. The model family is chosen by Hanssen–Kuipers score on 2018–2019, after that threshold has been applied. Test years are 2020–2025.

Hybrid models use two blocked tests:

1. Train on 2020, test on 2022.
2. Train on August 2020, test on September–October 2020.

For the community comparison, 25% of the training rows choose the threshold when at least 24 training rows are available. That August holdout is a random seed-42 split of the training days.

## Models

Baselines are persistence, monthly climatology, the filtered meteoblue scientific forecast, and the farmer forecast.

Learned climate models are logistic regression and random forest. Climate probabilities are calibrated with 3-fold `GroupKFold` on community-year groups. Community probabilities are calibrated with time-ordered `TimeSeriesSplit`. Isotonic regression is used when both classes have at least 12 training cases; otherwise Platt scaling is used.

Ablations compare scientific-only, indicator-only, satellite/climate-only, and the full hybrid feature sets with the same logistic and random-forest learners.

## Metrics

Accuracy is reported, but the decision metrics are hit rate, false-alarm rate, Hanssen–Kuipers score, Brier score, Brier skill score relative to monthly climatology, ROC AUC, and a block-bootstrap 95% interval for HK. Climate intervals resample community-year blocks. Community intervals resample 7-day date blocks, with 14-day and 21-day sensitivity. Paired differences against monthly climatology use the same blocks. Delta Brier is Brier(climatology) minus Brier(model). The primary threshold search is 0.20 to 0.80. A sensitivity search uses 0.02 to 0.98.

## Limits

The published community records do not cover onset months. Hybrid onset claims are therefore out of scope. Climate products disagree with local gauges on individual days. The community comparison is too small for a skill claim.
