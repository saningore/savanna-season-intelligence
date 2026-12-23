from __future__ import annotations

import json
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from savanna_season.config import load_config
from savanna_season.http import download_file, get_json
from savanna_season.paths import (
    INTERIM_DIR,
    RAW_DIR,
    SUTANTO_DATA,
    SUTANTO_DIR,
    SUTANTO_ZIP,
)


def year_chunks(start: str, end: str, size: int = 5) -> list[tuple[str, str]]:
    start_year = int(start[:4])
    end_year = int(end[:4])
    chunks = []
    year = start_year
    while year <= end_year:
        chunk_end = min(year + size - 1, end_year)
        chunk_start_date = start if year == start_year else f"{year}-01-01"
        chunk_end_date = end if chunk_end == end_year else f"{chunk_end}-12-31"
        chunks.append((chunk_start_date, chunk_end_date))
        year = chunk_end + 1
    return chunks


def acquire_sutanto(config: dict | None = None) -> Path:
    config = config or load_config()
    SUTANTO_DIR.mkdir(parents=True, exist_ok=True)
    if not SUTANTO_ZIP.exists() or SUTANTO_ZIP.stat().st_size < 1_000_000:
        download_file(config["sources"]["fourtu"]["url"], SUTANTO_ZIP)
    unpacked = SUTANTO_DIR / "unpacked"
    if not (unpacked / "README.txt").exists():
        with zipfile.ZipFile(SUTANTO_ZIP) as archive:
            archive.extractall(unpacked)
    data_zip = unpacked / "Data.zip"
    script_zip = unpacked / "Script.zip"
    if data_zip.exists() and not SUTANTO_DATA.exists():
        with zipfile.ZipFile(data_zip) as archive:
            archive.extractall(unpacked / "Data")
    if script_zip.exists() and not (unpacked / "Script" / "Script").exists():
        with zipfile.ZipFile(script_zip) as archive:
            archive.extractall(unpacked / "Script")
    if not SUTANTO_DATA.exists():
        raise FileNotFoundError(f"Published data folder missing: {SUTANTO_DATA}")
    return SUTANTO_DATA


def _open_meteo_frame(payload: dict, community: dict) -> pd.DataFrame:
    daily = payload["daily"]
    frame = pd.DataFrame(daily)
    frame = frame.rename(columns={"time": "date"})
    frame["date"] = pd.to_datetime(frame["date"])
    frame["community"] = community["id"]
    frame["latitude"] = community["latitude"]
    frame["longitude"] = community["longitude"]
    frame["source"] = "open-meteo-era5"
    return frame


def acquire_open_meteo(config: dict | None = None) -> Path:
    config = config or load_config()
    out_dir = RAW_DIR / "open_meteo"
    out_dir.mkdir(parents=True, exist_ok=True)
    daily_vars = ",".join(
        [
            "precipitation_sum",
            "rain_sum",
            "temperature_2m_max",
            "temperature_2m_min",
            "et0_fao_evapotranspiration",
            "soil_moisture_0_to_7cm_mean",
            "soil_moisture_7_to_28cm_mean",
            "shortwave_radiation_sum",
            "wind_speed_10m_max",
        ]
    )
    frames = []
    for community in config["communities"]:
        community_frames = []
        for start, end in year_chunks(config["climate_start"], config["climate_end"]):
            cache = out_dir / f"{community['id']}_{start}_{end}.json"
            if cache.exists():
                payload = json.loads(cache.read_text(encoding="utf-8"))
            else:
                try:
                    payload = get_json(
                        config["sources"]["open_meteo"]["url"],
                        params={
                            "latitude": community["latitude"],
                            "longitude": community["longitude"],
                            "start_date": start,
                            "end_date": end,
                            "daily": daily_vars,
                            "models": config["sources"]["open_meteo"]["model"],
                            "timezone": config["timezone"],
                        },
                    )
                except RuntimeError as exc:
                    print(f"Open-Meteo chunk skipped for {community['id']} {start} to {end}: {exc}")
                    continue
                if isinstance(payload, dict) and payload.get("error"):
                    print(f"Open-Meteo chunk skipped for {community['id']} {start} to {end}: {payload}")
                    continue
                cache.write_text(json.dumps(payload), encoding="utf-8")
            community_frames.append(_open_meteo_frame(payload, community))
        frames.append(pd.concat(community_frames, ignore_index=True))
    panel = pd.concat(frames, ignore_index=True).drop_duplicates(["community", "date"])
    out = INTERIM_DIR / "open_meteo_daily.csv"
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out, index=False)
    return out


def acquire_wur_chirps(config: dict | None = None) -> Path:
    config = config or load_config()
    out_dir = RAW_DIR / "wur_chirps"
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for community in config["communities"]:
        community_frames = []
        for start, end in year_chunks(config["climate_start"], config["climate_end"]):
            cache = out_dir / f"{community['id']}_{start}_{end}.json"
            if cache.exists():
                payload = json.loads(cache.read_text(encoding="utf-8"))
            else:
                payload = get_json(
                    config["sources"]["wur_chirps"]["url"],
                    params={
                        "latitude": community["latitude"],
                        "longitude": community["longitude"],
                        "startdate": start.replace("-", ""),
                        "enddate": end.replace("-", ""),
                    },
                )
                cache.write_text(json.dumps(payload), encoding="utf-8")
            rows = payload["weather_variables"]
            frame = pd.DataFrame(rows)
            frame["date"] = pd.to_datetime(frame["day"]).dt.tz_localize(None)
            frame = frame.drop(columns=["day"])
            frame = frame.rename(
                columns={
                    "precipitation": "chirps_mm",
                    "temperature_avg": "agera5_tavg",
                    "temperature_max": "agera5_tmax",
                    "temperature_min": "agera5_tmin",
                    "vapourpressure": "agera5_vapourpressure",
                    "radiation": "agera5_radiation",
                    "windspeed": "agera5_windspeed",
                }
            )
            frame["community"] = community["id"]
            frame["chirps_grid_latitude"] = payload["location_info"]["grid_chirps_latitude"]
            frame["chirps_grid_longitude"] = payload["location_info"]["grid_chirps_longitude"]
            community_frames.append(frame)
        frames.append(pd.concat(community_frames, ignore_index=True))
    panel = pd.concat(frames, ignore_index=True).drop_duplicates(["community", "date"])
    out = INTERIM_DIR / "wur_chirps_daily.csv"
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out, index=False)
    return out


def acquire_nasa_power(config: dict | None = None) -> Path:
    config = config or load_config()
    out_dir = RAW_DIR / "nasa_power"
    out_dir.mkdir(parents=True, exist_ok=True)
    parameters = "PRECTOTCORR,T2M,T2M_MAX,T2M_MIN,RH2M,GWETROOT,GWETTOP,ALLSKY_SFC_SW_DWN"
    frames = []
    for community in config["communities"]:
        community_frames = []
        for start, end in year_chunks(config["climate_start"], config["climate_end"]):
            cache = out_dir / f"{community['id']}_{start}_{end}.json"
            if cache.exists():
                payload = json.loads(cache.read_text(encoding="utf-8"))
            else:
                payload = get_json(
                    config["sources"]["nasa_power"]["url"],
                    params={
                        "parameters": parameters,
                        "community": "AG",
                        "longitude": community["longitude"],
                        "latitude": community["latitude"],
                        "start": start.replace("-", ""),
                        "end": end.replace("-", ""),
                        "format": "JSON",
                    },
                )
                cache.write_text(json.dumps(payload), encoding="utf-8")
            series = payload["properties"]["parameter"]
            frame = pd.DataFrame(series)
            frame.index = pd.to_datetime(frame.index, format="%Y%m%d")
            frame = frame.reset_index(names="date")
            frame = frame.replace(-999.0, pd.NA)
            frame["community"] = community["id"]
            community_frames.append(frame)
        frames.append(pd.concat(community_frames, ignore_index=True))
    panel = pd.concat(frames, ignore_index=True).drop_duplicates(["community", "date"])
    out = INTERIM_DIR / "nasa_power_daily.csv"
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out, index=False)
    return out


def verify_chirps_cog(sample_dates: list[str] | None = None, config: dict | None = None) -> Path:
    """Sample official CHC CHIRPS v3 COGs at community points for provenance checks."""
    import os

    import rasterio

    config = config or load_config()
    os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"
    os.environ["CPL_VSIL_CURL_ALLOWED_EXTENSIONS"] = ".tif,.cog"
    sample_dates = sample_dates or ["2020-08-15", "2022-07-23", "2022-09-10"]
    rows = []
    for day in sample_dates:
        year, month, date_day = day.split("-")
        url = config["sources"]["chirps_cog"]["url_template"].format(year=year, month=month, day=date_day)
        try:
            with rasterio.open("/vsicurl/" + url) as src:
                for community in config["communities"]:
                    value = float(list(src.sample([(community["longitude"], community["latitude"])]))[0][0])
                    rows.append(
                        {
                            "date": day,
                            "community": community["id"],
                            "chirps_v3_sat_mm": value,
                            "source_url": url,
                            "status": "ok",
                        }
                    )
        except Exception as exc:
            rows.append(
                {
                    "date": day,
                    "community": "",
                    "chirps_v3_sat_mm": None,
                    "source_url": url,
                    "status": f"unavailable: {exc}",
                }
            )
    out = INTERIM_DIR / "chirps_cog_verification.csv"
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    return out


def acquire_all(config: dict | None = None) -> dict[str, str]:
    config = config or load_config()
    outputs = {
        "sutanto": str(acquire_sutanto(config)),
        "open_meteo": str(acquire_open_meteo(config)),
        "wur_chirps": str(acquire_wur_chirps(config)),
        "nasa_power": str(acquire_nasa_power(config)),
        "chirps_cog_verification": str(verify_chirps_cog(config=config)),
        "open_meteo_note": "Open-Meteo may skip a chunk if the hourly request limit is reached; rerun download_all.py later to fill gaps.",
    }
    manifest = {
        "created_utc": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "climate_start": config["climate_start"],
        "climate_end": config["climate_end"],
        "outputs": outputs,
        "licences": {
            "sutanto2025": "CC BY-NC 4.0; cite Sutanto and Bosdijk 2025; do not republish phone numbers or personal names",
            "open_meteo_era5": "Open-Meteo terms; ERA5 Copernicus",
            "chirps": "CHIRPS / WUR AgERA5-CHIRPS API; CHC data",
            "nasa_power": "NASA POWER",
        },
    }
    manifest_path = INTERIM_DIR / "acquisition_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    outputs["manifest"] = str(manifest_path)
    return outputs
