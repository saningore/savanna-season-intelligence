# How the datasets are obtained

This project uses four real data sources. No Indigenous observations are invented. Community rain, forecasts, and ecological indicators come only from the published northern Ghana archive. Climate covariates come from public archives.

## 1. Published community dataset

**What it is.** Farmer rain observations, farmer rain forecasts, meteoblue scientific forecasts, and ecological indicator observations from Yapalsi, Nakpanzoo, Gbullung, Nabogu, Gushie, and Diare.

**Who published it.** Sutanto, S.J. and Bosdijk, J. (2025). *Data and script used in the paper: Next-generation hybrid precipitation forecasts that integrate indigenous knowledge using machine learning.* 4TU.ResearchData.

**DOI.** [10.4121/e9746810-a395-4e23-bccd-c4cd7d0e4459.v2](https://doi.org/10.4121/e9746810-a395-4e23-bccd-c4cd7d0e4459.v2)

**Licence.** CC BY-NC 4.0. Non-commercial research use with attribution.

**How to download.**

1. Open the DOI page, or download the versioned archive directly:
   `https://data.4tu.nl/ndownloader/items/e9746810-a395-4e23-bccd-c4cd7d0e4459/versions/2`
2. The download is a zip that contains `README.txt`, `Data.zip`, and `Script.zip`.
3. Unpack `Data.zip`. The working tables used here are:
   - `indicator_data_only.csv`
   - `start_data/farmers/Indicators - Copy.csv`
   - `Farmer_observations.csv`
   - `MB_prob_prec_total.csv`
   - `farmer_forecast_combined.csv`
   - `time_to_rain.csv`
   - `regions (meteoblue).csv`

**Coverage.** August–October 2020 and July–October 2022. Indicator days are complete for 2020 (92 days) and sparse for 2022 (16 usable days after the published exclusions).

**Privacy rule.** The archive also contains `Users.csv` and related files with names and phone numbers. Those fields are not used in modelling and must not be republished.

**Reproduce the download.**

```powershell
python scripts/download_all.py
```

The script stores the archive under `data/raw/sutanto2025/`.

## 2. CHIRPS rainfall and AgERA5 weather

**What it is.** Daily CHIRPS rainfall at 0.05°, plus AgERA5 temperature, vapour pressure, radiation, and wind.

**Why this source.** CHIRPS is the Africa rainfall product used for season onset, dry spells, and planting windows. The Wageningen AgERA5-CHIRPS API returns a point time series, so the project does not need to download continent-scale rasters for every day.

**Endpoint.**

```text
https://agera5.containers.wur.nl/api/v1/get_agera5_chirps
  ?latitude=9.76
  &longitude=-0.79
  &startdate=19910101
  &enddate=19951231
```

**Official CHIRPS files.** The Climate Hazards Center publishes CHIRPS v3 daily cloud-optimised GeoTIFFs:

```text
https://data.chc.ucsb.edu/products/CHIRPS/v3.0/daily/final/sat/cogs/{year}/chirps-v3.0.sat.{year}.{month}.{day}.cog
```

The pipeline samples those official files at the six community coordinates on selected dates and stores the comparison in `data/interim/chirps_cog_verification.csv`. CHIRPS v2 production ends after December 2026, so the verification uses v3.

**Community coordinates.** Taken from the published meteoblue region geometries:

| Community | Latitude | Longitude |
| --- | --- | --- |
| Nakpanzoo | 9.76 | -0.79 |
| Yapalsi | 9.72 | -0.76 |
| Gbulung | 9.51 | -1.02 |
| Gushie | 9.81 | -0.86 |
| Diare | 9.87 | -0.87 |
| Nabogu | 9.74 | -0.82 |

## 3. ERA5 soil moisture and weather from Open-Meteo

**What it is.** Daily ERA5 precipitation, temperature, FAO evapotranspiration, radiation, wind, and soil moisture.

**Endpoint.**

```text
https://archive-api.open-meteo.com/v1/archive
  ?latitude=9.76
  &longitude=-0.79
  &start_date=1991-01-01
  &end_date=1995-12-31
  &daily=precipitation_sum,rain_sum,temperature_2m_max,temperature_2m_min,et0_fao_evapotranspiration,soil_moisture_0_to_7cm_mean,soil_moisture_7_to_28cm_mean,shortwave_radiation_sum,wind_speed_10m_max
  &models=era5
  &timezone=Africa/Accra
```

ERA5 is a reanalysis, about 25 km. It is used for soil moisture and weather covariates. Farmer gauges remain the target on community observation days.

## 4. NASA POWER

**What it is.** Daily precipitation, temperature, humidity, root-zone and surface soil wetness, and solar radiation from NASA POWER, MERRA-2 based.

**Endpoint.**

```text
https://power.larc.nasa.gov/api/temporal/daily/point
  ?parameters=PRECTOTCORR,T2M,T2M_MAX,T2M_MIN,RH2M,GWETROOT,GWETTOP,ALLSKY_SFC_SW_DWN
  &community=AG
  &longitude=-0.79
  &latitude=9.76
  &start=19910101
  &end=19951231
  &format=JSON
```

POWER is an independent public check on rainfall and soil wetness.

## 5. What still has to be collected in the field

The published indicators cover the late rainy season only. A planting-calendar paper also needs March–July records:

- community-approved onset indicators
- daily rain-gauge totals
- planting and replanting dates
- consent, ethics approval, and a CARE agreement

Until that season is collected, onset and early planting-window models in this repository are climate-only. They are labelled as such.

## 6. Download order used by the code

1. Confirm or refresh the 4TU archive.
2. Download CHIRPS/AgERA5 for each community, 1991–2025, in five-year chunks.
3. Download ERA5 from Open-Meteo for the same places and dates.
4. Download NASA POWER for the same places and dates.
5. Sample official CHIRPS v3 COGs for provenance checks.
6. Write `data/interim/acquisition_manifest.json`.

## 7. Access dates and stored API versions

All climate and community downloads used in the current tables were stored on 22 December 2026 (Africa/Accra).

- The 4TU archive is Sutanto and Bosdijk (2025), version 2.
- CHIRPS and AgERA5 came from `https://agera5.containers.wur.nl/api/v1/get_agera5_chirps`. The stored JSON records a successful retrieval and the requested point. It does not record a separate product-version string. Labels use the `chirps_mm` series from that point API.
- ERA5 came from the Open-Meteo Historical Weather API, `https://archive-api.open-meteo.com/v1/archive`, with `models=era5`. The stored responses record timezone Africa/Accra. They do not record a separate Open-Meteo software version.
- NASA POWER daily files record `POWER Daily API` version `v2.10.6`.

A later download can change if a provider revises the archive. The scores in this project use the files stored on 22 December 2026.

## 8. What happened in the 22 December 2026 download

- The 4TU archive downloaded and unpacked successfully.
- CHIRPS/AgERA5 and NASA POWER downloaded for all six communities, 1991–2025.
- Open-Meteo first reached its hourly request limit before Nabogu 2021–2025 could be fetched. After the limit reset, those Nabogu ERA5 days were downloaded. The processed climate table now contains the original Nabogu records, and no ERA5 gap fill remains.
- One official CHIRPS v3 COG sample succeeded earlier the same day: on 2022-07-23 the CHC file gave about 40.0 mm at Nakpanzoo and 43.1 mm at Yapalsi, and the WUR point API gave 41.2 mm at Nakpanzoo. Later CHC requests returned HTTP 429, so the verification file records that limit.

Raw downloads stay in `data/raw/`. Processed, de-identified tables are written to `data/processed/`.
