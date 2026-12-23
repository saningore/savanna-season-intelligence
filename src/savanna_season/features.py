from __future__ import annotations

import numpy as np
import pandas as pd

from savanna_season.preprocess import INDICATOR_COLUMNS

CLIMATE_FEATURES = [
    "chirps_lag1",
    "chirps_lag3",
    "chirps_lag7",
    "chirps_lag14",
    "era5_lag1",
    "era5_lag7",
    "power_lag1",
    "power_lag7",
    "soil_lag1",
    "soil_deep_lag1",
    "gwetroot_lag1",
    "tmax_lag1",
    "dry_streak_lag1",
    "doy_sin",
    "doy_cos",
    "month",
]


def add_climate_features(panel: pd.DataFrame) -> pd.DataFrame:
    frames = []
    for _, group in panel.groupby("community", sort=False):
        group = group.sort_values("date").copy()
        group["chirps_lag1"] = group["chirps_mm"].shift(1)
        group["chirps_lag3"] = group["chirps_mm"].shift(1).rolling(3, min_periods=1).sum()
        group["chirps_lag7"] = group["chirps_mm"].shift(1).rolling(7, min_periods=1).sum()
        group["chirps_lag14"] = group["chirps_mm"].shift(1).rolling(14, min_periods=1).sum()
        group["era5_lag1"] = group["precipitation_sum"].shift(1)
        group["era5_lag7"] = group["precipitation_sum"].shift(1).rolling(7, min_periods=1).sum()
        group["power_lag1"] = group["PRECTOTCORR"].shift(1)
        group["power_lag7"] = group["PRECTOTCORR"].shift(1).rolling(7, min_periods=1).sum()
        group["soil_lag1"] = group["soil_moisture_0_to_7cm_mean"].shift(1)
        group["soil_deep_lag1"] = group["soil_moisture_7_to_28cm_mean"].shift(1)
        group["gwetroot_lag1"] = group["GWETROOT"].shift(1)
        group["tmax_lag1"] = group["temperature_2m_max"].shift(1)
        group["dry_streak_lag1"] = group["dry_streak"].shift(1)
        doy = group["date"].dt.dayofyear
        group["doy_sin"] = np.sin(2 * np.pi * doy / 366)
        group["doy_cos"] = np.cos(2 * np.pi * doy / 366)
        group["month"] = group["date"].dt.month
        frames.append(group)
    return pd.concat(frames, ignore_index=True)


def _calendar_lags(group: pd.DataFrame) -> pd.DataFrame:
    group = group.sort_values("date").copy()
    daily = group.set_index("date").asfreq("D")
    daily["farmer_rain_lag1"] = daily["farmer_rain_mm"].shift(1)
    daily["farmer_rain_lag3"] = daily["farmer_rain_mm"].shift(1).rolling(3, min_periods=3).sum()
    daily["chirps_lag1"] = daily["chirps_mm"].shift(1)
    daily["chirps_lag7"] = daily["chirps_mm"].shift(1).rolling(7, min_periods=7).sum()
    daily["soil_lag1"] = daily["soil_moisture_0_to_7cm_mean"].shift(1)
    daily["power_lag1"] = daily["PRECTOTCORR"].shift(1)
    daily["rain_next_day"] = daily["farmer_rain_day"].shift(-1)
    lagged = daily[
        [
            "farmer_rain_lag1",
            "farmer_rain_lag3",
            "chirps_lag1",
            "chirps_lag7",
            "soil_lag1",
            "power_lag1",
            "rain_next_day",
        ]
    ]
    group = group.drop(columns=[column for column in lagged.columns if column in group.columns])
    return group.merge(lagged, left_on="date", right_index=True, how="left")


def add_hybrid_features(hybrid: pd.DataFrame) -> pd.DataFrame:
    frames = [_calendar_lags(group) for _, group in hybrid.groupby("community", sort=False)]
    frame = pd.concat(frames, ignore_index=True).sort_values(["community", "date"]).reset_index(drop=True)
    doy = frame["date"].dt.dayofyear
    frame["doy_sin"] = np.sin(2 * np.pi * doy / 366)
    frame["doy_cos"] = np.cos(2 * np.pi * doy / 366)
    frame["rain_same_day"] = frame["farmer_rain_day"]
    dry = (frame["farmer_rain_mm"].fillna(np.inf) <= 0).astype(float)
    dry[frame["farmer_rain_mm"].isna()] = np.nan
    future = []
    values = dry.to_numpy()
    dates = frame["date"].to_list()
    for i in range(len(frame)):
        window_idx = []
        for step in range(1, 11):
            target = dates[i] + pd.Timedelta(days=step)
            matches = frame.index[(frame["date"] == target) & (frame["community"] == frame.at[i, "community"])]
            if len(matches) == 0:
                window_idx = []
                break
            window_idx.append(matches[0])
        if len(window_idx) < 10:
            future.append(np.nan)
            continue
        window = dry.loc[window_idx].to_numpy()
        if np.isnan(window).any():
            future.append(np.nan)
            continue
        best = run = 0
        for flag in window:
            run = run + 1 if flag == 1 else 0
            best = max(best, run)
        future.append(float(best >= 5))
    frame["dry_spell_ahead"] = future
    return frame


SCIENTIFIC_FEATURES = ["mb_rain_mm", "mb_rain_prob_filled", "scientific_rain"]
INDIGENOUS_FEATURES = INDICATOR_COLUMNS + ["farmer_forecast", "farmer_forecast_rain"]
HYBRID_CLIMATE_FEATURES = ["chirps_lag1", "chirps_lag7", "soil_lag1", "power_lag1", "farmer_rain_lag1", "farmer_rain_lag3", "doy_sin", "doy_cos"]
