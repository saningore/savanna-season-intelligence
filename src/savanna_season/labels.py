from __future__ import annotations

import numpy as np
import pandas as pd


def dry_day(rain: pd.Series, threshold_mm: float) -> pd.Series:
    return rain.fillna(np.inf) < threshold_mm


def consecutive_dry_lengths(is_dry: pd.Series) -> pd.Series:
    lengths = []
    run = 0
    for value in is_dry.astype(bool).tolist():
        run = run + 1 if value else 0
        lengths.append(run)
    return pd.Series(lengths, index=is_dry.index)


def future_max_dry_spell(is_dry: pd.Series, horizon: int) -> pd.Series:
    values = is_dry.astype(float).to_numpy()
    out = np.full(len(values), np.nan)
    for i in range(len(values) - horizon):
        window = values[i + 1 : i + 1 + horizon]
        if np.isnan(window).any():
            continue
        best = 0
        run = 0
        for flag in window:
            run = run + 1 if flag == 1 else 0
            best = max(best, run)
        out[i] = best
    return pd.Series(out, index=is_dry.index)


def detect_onset(
    dates: pd.Series,
    rain: pd.Series,
    year: int,
    search_start: str,
    search_end: str,
    wet_window_days: int,
    wet_window_mm: float,
    false_start_horizon_days: int,
    false_start_dry_days: int,
    dry_threshold_mm: float,
) -> pd.Timestamp | pd.NaT:
    frame = pd.DataFrame({"date": pd.to_datetime(dates), "rain": rain.to_numpy()})
    start = pd.Timestamp(f"{year}-{search_start}")
    end = pd.Timestamp(f"{year}-{search_end}")
    season = frame[(frame["date"] >= start) & (frame["date"] <= end + pd.Timedelta(days=false_start_horizon_days))]
    season = season.sort_values("date").reset_index(drop=True)
    if season.empty:
        return pd.NaT
    rain_values = season["rain"].to_numpy()
    date_values = season["date"].to_list()
    last_candidate = end
    for i in range(len(season) - wet_window_days + 1):
        day = date_values[i]
        if day > last_candidate:
            break
        window = rain_values[i : i + wet_window_days]
        if np.isnan(window).any() or window.sum() < wet_window_mm:
            continue
        horizon = rain_values[i + wet_window_days : i + wet_window_days + false_start_horizon_days]
        if len(horizon) < false_start_horizon_days or np.isnan(horizon).any():
            continue
        dry_run = 0
        false_start = False
        for value in horizon:
            dry_run = dry_run + 1 if value < dry_threshold_mm else 0
            if dry_run >= false_start_dry_days:
                false_start = True
                break
        if not false_start:
            return pd.Timestamp(day)
    return pd.NaT


def detect_cessation(
    dates: pd.Series,
    rain: pd.Series,
    year: int,
    search_start: str,
    dry_spell_days: int,
    dry_threshold_mm: float,
) -> pd.Timestamp | pd.NaT:
    frame = pd.DataFrame({"date": pd.to_datetime(dates), "rain": rain.to_numpy()}).sort_values("date")
    start = pd.Timestamp(f"{year}-{search_start}")
    end = pd.Timestamp(f"{year}-12-15")
    season = frame[(frame["date"] >= start) & (frame["date"] <= end)].reset_index(drop=True)
    if len(season) < dry_spell_days:
        return pd.NaT
    rain_values = season["rain"].to_numpy()
    for i in range(len(season) - dry_spell_days + 1):
        window = rain_values[i : i + dry_spell_days]
        if np.isnan(window).any():
            continue
        if np.all(window < dry_threshold_mm):
            return pd.Timestamp(season.loc[i, "date"])
    return pd.NaT


def add_climate_labels(panel: pd.DataFrame, config: dict) -> pd.DataFrame:
    rain_col = "chirps_mm"
    threshold = float(config["rain_day_mm"])
    labelled = []
    onset_cfg = config["onset"]
    cessation_cfg = config["cessation"]
    dry_cfg = config["dry_spell"]
    for community, group in panel.groupby("community", sort=False):
        group = group.sort_values("date").copy()
        group["is_dry"] = dry_day(group[rain_col], threshold)
        group["dry_streak"] = consecutive_dry_lengths(group["is_dry"])
        group["rain_next_day"] = (group[rain_col].shift(-1) >= threshold).astype("float")
        group.loc[group[rain_col].shift(-1).isna(), "rain_next_day"] = np.nan
        group["future_dry_spell_len"] = future_max_dry_spell(group["is_dry"], int(dry_cfg["horizon_days"]))
        group["dry_spell_ahead"] = (group["future_dry_spell_len"] >= int(dry_cfg["min_length_days"])).astype("float")
        group.loc[group["future_dry_spell_len"].isna(), "dry_spell_ahead"] = np.nan
        group["year"] = group["date"].dt.year
        group["onset_date"] = pd.NaT
        group["cessation_date"] = pd.NaT
        for year, year_group in group.groupby("year"):
            onset = detect_onset(
                year_group["date"],
                year_group[rain_col],
                int(year),
                onset_cfg["search_start"],
                onset_cfg["search_end"],
                int(onset_cfg["wet_window_days"]),
                float(onset_cfg["wet_window_mm"]),
                int(onset_cfg["false_start_horizon_days"]),
                int(onset_cfg["false_start_dry_days"]),
                threshold,
            )
            cessation = detect_cessation(
                year_group["date"],
                year_group[rain_col],
                int(year),
                cessation_cfg["search_start"],
                int(cessation_cfg["dry_spell_days"]),
                threshold,
            )
            group.loc[group["year"] == year, "onset_date"] = onset
            group.loc[group["year"] == year, "cessation_date"] = cessation
        group["onset_date"] = pd.to_datetime(group["onset_date"])
        group["cessation_date"] = pd.to_datetime(group["cessation_date"])
        group["days_to_onset"] = (group["onset_date"] - group["date"]).dt.days
        group["onset_within_14d"] = ((group["days_to_onset"] >= 0) & (group["days_to_onset"] <= 14)).astype("float")
        group.loc[group["onset_date"].isna(), "onset_within_14d"] = np.nan
        after_onset = group["onset_date"].notna() & (group["date"] >= group["onset_date"])
        before_cessation = group["cessation_date"].isna() | (group["date"] < group["cessation_date"])
        in_season = after_onset & before_cessation
        group["in_growing_season"] = in_season.astype(int)
        group["planting_window"] = (
            in_season
            & ((group["date"] - group["onset_date"]).dt.days <= int(config["planting"]["days_after_onset"]))
        ).astype(int)
        group["replant_risk"] = np.where(in_season, group["dry_spell_ahead"], np.nan)
        labelled.append(group)
    return pd.concat(labelled, ignore_index=True)
