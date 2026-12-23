# Savanna season intelligence

Research implementation for a northern Ghana farm-calendar forecast: rainy-season onset, 10-day dry-spell risk, and the planting or replanting window.

This repository downloads real public data, builds a reproducible pipeline, and evaluates climate-only and hybrid models. It does not invent Indigenous observations, and it does not claim that a paper has been published.

## What is implemented

- Acquisition of the published 4TU community archive, CHIRPS/AgERA5, ERA5 via Open-Meteo, and NASA POWER
- De-identified daily tables for six communities
- Season labels for onset, cessation, dry spells, and planting windows
- Season-blocked and year-blocked evaluation
- Baselines, hybrid models, calibration, ablation, and reliability plots

## Setup

```powershell
cd D:\Others\SAFI\research\savanna-season-intelligence
python -m pip install -r requirements.txt
python scripts/run_tests.py
python scripts/download_all.py
python scripts/run_pipeline.py
```

## Where to read next

- Dataset sources and download steps: `docs/DATA_ACQUISITION.md`
- Datasheet: `docs/DATASHEET.md`
- Methods: `docs/METHODS.md`
- Ethics and CARE: `docs/ETHICS_AND_CARE.md`
- Results after a pipeline run: `docs/RESULTS.md`
- Unpublished baseline manuscript: `manuscript/savanna-season-baseline-manuscript.md`
- Cover letter draft: `manuscript/cover-letter-draft.md`
- Items only the author can provide: `manuscript/WHAT_REMAINS.md`

## Licence and attribution

Analysis code is released under the MIT licence in `LICENSE`. The 4TU community data remain under CC BY-NC 4.0 and must be cited as Sutanto and Bosdijk (2025), DOI 10.4121/e9746810-a395-4e23-bccd-c4cd7d0e4459.v2. Do not republish names or phone numbers from the raw archive. Climate products remain under the licences of CHIRPS, ERA5, AgERA5, NASA POWER, and Open-Meteo.

Public repository: https://github.com/saningore/savanna-season-intelligence

Archive DOI for release `v1.0.3`: [10.5281/zenodo.25562536](https://doi.org/10.5281/zenodo.25562536)

All-versions DOI: [10.5281/zenodo.25561903](https://doi.org/10.5281/zenodo.25561903)
