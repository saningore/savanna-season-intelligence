# Datasheet

## Dataset name

Savanna season intelligence daily tables for northern Ghana, built from published community records and public climate archives.

## Motivation

Farmers need onset, dry-spell, and planting-window information. The published 2025 hybrid forecast predicts rain or no rain. This datasheet documents the tables used to extend that work to the farm calendar.

## Composition

### Community table

One row per published indicator day. The pipeline table contains 108 rows.

- 2020: 92 days, August–October, Yapalsi/Nakpanzoo pool
- 2022: 16 days with usable indicators after the published exclusions
- Fields: ecological indicators, farmer rain, farmer forecast, meteoblue rain amount and probability, lagged climate covariates
- Personal identifiers are removed

### Climate table

One row per community-day for Nakpanzoo, Yapalsi, Gbulung, Gushie, Diare, and Nabogu, 1991–2025. The pipeline table contains 76,704 rows.

- CHIRPS rainfall and AgERA5 weather from the Wageningen point API
- ERA5 precipitation, soil moisture, and weather from Open-Meteo
- NASA POWER precipitation and soil wetness
- Labels: onset, cessation, next-day rain, dry spell ahead, planting window, replant risk

## Collection process

Community records were collected by the DROP / farmer-support studies and released by Sutanto and Bosdijk. This project did not collect new Indigenous observations. Climate records were downloaded from the public APIs listed in `docs/DATA_ACQUISITION.md`.

## Preprocessing

- Dates are parsed to ISO days.
- Community names are normalised.
- 2020 indicator rows have no community label in the published file, so climate covariates are the mean of Nakpanzoo and Yapalsi.
- Scientific rain follows the published filter: amount at least 1 mm and probability at least 60% when probability is present.
- Features for next-day and dry-spell tasks use only information available before the target window.

## Uses

Suitable for non-commercial research on hybrid forecasts and season-calendar methods in these communities.

Not suitable for operational advice, commercial reuse of the 4TU data, or transfer to other districts without a new evaluation.

## Distribution

Processed tables stay in this research folder. The raw 4TU archive should be obtained from the DOI, not redistributed with personal contact fields.

## Maintenance

Climate downloads can be refreshed by rerunning `scripts/download_all.py`. New community seasons require consent and ethics approval before they are added.
