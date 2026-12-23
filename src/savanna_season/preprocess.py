from __future__ import annotations

import pandas as pd

from savanna_season.paths import INTERIM_DIR, PROCESSED_DIR, SUTANTO_DATA

INDICATOR_COLUMNS = [
    "scorching_sun",
    "strong_wind_W_E_direction",
    "dark_clouds",
    "bird_sounds",
    "ants_carry_food_to_hole",
    "frogs_squeaking",
    "red_circle_around_moon",
    "dew",
    "Other",
    "Duck",
    "mosquito",
]


def _normalise_community(value) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip().lower().replace(" ", "")
    mapping = {
        "nakpanzoo": "nakpanzoo",
        "yapalsi": "yapalsi",
        "gbullung": "gbulung",
        "gbulung": "gbulung",
        "nabogu": "nabogu",
        "gushie": "gushie",
        "diare": "diare",
        "diari": "diare",
    }
    return mapping.get(text)


def load_published_tables() -> dict[str, pd.DataFrame]:
    indicators = pd.read_csv(SUTANTO_DATA / "indicator_data_only.csv", parse_dates=["Date"])
    raw_indicators = pd.read_csv(SUTANTO_DATA / "start_data" / "farmers" / "Indicators - Copy.csv", sep=";")
    raw_indicators["Date"] = pd.to_datetime(raw_indicators["Date"], format="%d-%m-%Y")
    raw_indicators["community"] = raw_indicators["Community"].map(_normalise_community)
    observations = pd.read_csv(SUTANTO_DATA / "Farmer_observations.csv", parse_dates=["datetime"])
    observations = observations.rename(columns={"datetime": "date", "value": "farmer_rain_mm"})
    meteoblue = pd.read_csv(SUTANTO_DATA / "MB_prob_prec_total.csv", parse_dates=["datetime"])
    meteoblue = meteoblue.rename(
        columns={
            "datetime": "date",
            "value_x": "mb_rain_mm",
            "cat_x": "mb_rain_cat",
            "value_y": "mb_rain_prob",
            "cat_y": "mb_prob_cat",
        }
    )
    farmer_forecast = pd.read_csv(SUTANTO_DATA / "farmer_forecast_combined.csv")
    farmer_forecast.columns = ["date", "farmer_forecast"]
    farmer_forecast["date"] = pd.to_datetime(farmer_forecast["date"])
    farmer_forecast_2022 = build_2022_farmer_forecast()
    time_to_rain = pd.read_csv(SUTANTO_DATA / "time_to_rain.csv", parse_dates=["datetime"])
    time_to_rain = time_to_rain.rename(columns={"datetime": "date"})
    return {
        "indicators": indicators,
        "raw_indicators": raw_indicators,
        "observations": observations,
        "meteoblue": meteoblue,
        "farmer_forecast": farmer_forecast,
        "farmer_forecast_2022": farmer_forecast_2022,
        "time_to_rain": time_to_rain,
    }


REGION_TO_COMMUNITY = {
    2: "nakpanzoo",
    3: "yapalsi",
    4: "gbulung",
    6: "gushie",
    7: "diare",
    8: "nabogu",
}


def build_2022_farmer_forecast() -> pd.DataFrame:
    """Rebuild 2022 community forecasts from DROP categories. Names and phone numbers are not retained."""
    observations = pd.read_csv(SUTANTO_DATA / "data-1662467666108 - observations.csv", parse_dates=["datetime"])
    users = pd.read_csv(SUTANTO_DATA / "Users.csv", usecols=["id", "regionid", "locationid"])
    forecasts = observations.loc[observations["datasourcecode"] == "user_local_forecast"].copy()
    forecasts = forecasts.merge(users, left_on="userid", right_on="id", how="left")
    forecasts["community"] = forecasts["regionid"].map(REGION_TO_COMMUNITY)
    forecasts = forecasts.dropna(subset=["community"])
    daily = (
        forecasts.groupby(["community", "datetime"], as_index=False)["value"]
        .mean()
        .rename(columns={"datetime": "date", "value": "farmer_forecast_community"})
    )
    return daily


def build_climate_panel() -> pd.DataFrame:
    chirps = pd.read_csv(INTERIM_DIR / "wur_chirps_daily.csv", parse_dates=["date"])
    era5 = pd.read_csv(INTERIM_DIR / "open_meteo_daily.csv", parse_dates=["date"])
    power = pd.read_csv(INTERIM_DIR / "nasa_power_daily.csv", parse_dates=["date"])
    era5 = era5.drop(columns=["latitude", "longitude", "source"], errors="ignore")
    panel = chirps.merge(era5, on=["community", "date"], how="outer")
    panel = panel.merge(power, on=["community", "date"], how="outer")
    panel = panel.sort_values(["community", "date"]).reset_index(drop=True)
    panel = fill_missing_era5_from_nearest(panel)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    panel.to_csv(PROCESSED_DIR / "climate_panel_raw.csv", index=False)
    return panel


ERA5_COLUMNS = [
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

NEAREST_COMMUNITY = {
    "nabogu": "nakpanzoo",
    "nakpanzoo": "yapalsi",
    "yapalsi": "nakpanzoo",
    "gushie": "diare",
    "diare": "gushie",
    "gbulung": "nabogu",
}


def fill_missing_era5_from_nearest(panel: pd.DataFrame) -> pd.DataFrame:
    """Fill a missing ERA5 community-day from the nearest study community and flag the fill."""
    filled = panel.copy()
    filled["era5_gap_filled"] = 0
    era5_missing = filled["soil_moisture_0_to_7cm_mean"].isna()
    if not era5_missing.any():
        return filled
    lookup = filled.set_index(["community", "date"])
    for idx in filled.index[era5_missing]:
        community = filled.at[idx, "community"]
        date = filled.at[idx, "date"]
        donor = NEAREST_COMMUNITY.get(community)
        if donor is None or (donor, date) not in lookup.index:
            continue
        donor_row = lookup.loc[(donor, date)]
        if pd.isna(donor_row.get("soil_moisture_0_to_7cm_mean")):
            continue
        for column in ERA5_COLUMNS:
            if column in filled.columns:
                filled.at[idx, column] = donor_row[column]
        filled.at[idx, "era5_gap_filled"] = 1
    return filled


def build_hybrid_table(climate_panel: pd.DataFrame) -> pd.DataFrame:
    tables = load_published_tables()
    indicators = tables["indicators"].rename(columns={"Date": "date"})
    community_map = (
        tables["raw_indicators"]
        .dropna(subset=["community"])
        .groupby("Date")["community"]
        .agg(lambda values: values.mode().iloc[0] if len(values.mode()) else values.iloc[0])
    )
    hybrid = indicators.merge(tables["observations"], on="date", how="left")
    hybrid = hybrid.merge(tables["meteoblue"], on="date", how="left")
    hybrid = hybrid.merge(tables["farmer_forecast"], on="date", how="left")
    hybrid = hybrid.merge(tables["time_to_rain"][["date", "sameday", "1 day"]], on="date", how="left")
    hybrid["community"] = hybrid["date"].map(community_map)
    hybrid["season"] = hybrid["date"].dt.year
    hybrid["community_known"] = hybrid["community"].notna().astype(int)
    hybrid["community"] = hybrid["community"].fillna("nakpanzoo_yapalsi_pool")
    hybrid = hybrid.merge(tables["farmer_forecast_2022"], on=["community", "date"], how="left")
    hybrid["farmer_forecast"] = hybrid["farmer_forecast_community"].combine_first(hybrid["farmer_forecast"])
    hybrid = hybrid.drop(columns=["farmer_forecast_community"])

    climate = climate_panel.copy()
    pool = (
        climate[climate["community"].isin(["nakpanzoo", "yapalsi"])]
        .groupby("date", as_index=False)
        .mean(numeric_only=True)
    )
    pool["community"] = "nakpanzoo_yapalsi_pool"
    climate = pd.concat([climate, pool], ignore_index=True)
    keep = [
        "community",
        "date",
        "chirps_mm",
        "precipitation_sum",
        "soil_moisture_0_to_7cm_mean",
        "soil_moisture_7_to_28cm_mean",
        "temperature_2m_max",
        "PRECTOTCORR",
        "GWETROOT",
        "GWETTOP",
    ]
    hybrid = hybrid.merge(climate[keep], on=["community", "date"], how="left")
    hybrid["farmer_rain_day"] = (hybrid["farmer_rain_mm"] > 0).astype("float")
    hybrid.loc[hybrid["farmer_rain_mm"].isna(), "farmer_rain_day"] = pd.NA
    hybrid["mb_rain_prob_missing"] = hybrid["mb_rain_prob"].isna().astype(int)
    hybrid["mb_rain_prob_filled"] = hybrid["mb_rain_prob"].fillna(hybrid["mb_rain_prob"].median())
    hybrid["scientific_rain"] = (
        (hybrid["mb_rain_mm"].fillna(0) >= 1.0)
        & ((hybrid["mb_rain_prob"].isna()) | (hybrid["mb_rain_prob"] >= 60))
    ).astype(int)
    hybrid.loc[hybrid["mb_rain_prob"].notna() & (hybrid["mb_rain_prob"] < 60), "scientific_rain"] = 0
    hybrid["farmer_forecast_rain"] = (hybrid["farmer_forecast"].fillna(0) > 0).astype(int)
    hybrid = hybrid.sort_values("date").reset_index(drop=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    hybrid.to_csv(PROCESSED_DIR / "hybrid_daily.csv", index=False)
    return hybrid
