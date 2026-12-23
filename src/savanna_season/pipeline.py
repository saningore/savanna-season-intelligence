from __future__ import annotations

import json

import pandas as pd

from savanna_season.config import load_config
from savanna_season.evaluate import run_climate_experiments, run_hybrid_experiments, write_summary
from savanna_season.features import add_climate_features, add_hybrid_features
from savanna_season.labels import add_climate_labels
from savanna_season.paths import PROCESSED_DIR, REPORTS_DIR, TABLES_DIR
from savanna_season.plots import (
    plot_model_comparison,
    plot_monthly_climatology,
    plot_onset_distribution,
    plot_fair_community_comparison,
    plot_reliability,
)
from savanna_season.preprocess import build_climate_panel, build_hybrid_table


def run_pipeline() -> dict:
    config = load_config()
    climate = build_climate_panel()
    climate = add_climate_labels(climate, config)
    climate = add_climate_features(climate)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    climate.to_csv(PROCESSED_DIR / "climate_labelled.csv", index=False)

    hybrid = build_hybrid_table(climate)
    hybrid = add_hybrid_features(hybrid)
    hybrid.to_csv(PROCESSED_DIR / "hybrid_features.csv", index=False)

    climate_results, climate_predictions = run_climate_experiments(climate, config)
    hybrid_results, hybrid_predictions = run_hybrid_experiments(hybrid, config)
    write_summary(climate_results, hybrid_results)

    plot_monthly_climatology(climate)
    plot_onset_distribution(climate)
    plot_model_comparison(climate_results, "climate_hk_comparison.png", "Climate-only models, held-out years 2020-2025")
    plot_fair_community_comparison(hybrid_results)
    if not climate_predictions.empty:
        selection = pd.read_csv(TABLES_DIR / "climate_model_selection.csv")
        dry_model = selection.loc[selection["task"] == "dry_spell_ahead", "selected_model"].iloc[0]
        plot_reliability(climate_predictions, "dry_spell_ahead", dry_model, "reliability_climate_dryspell.png")

    onset_table = (
        climate.dropna(subset=["onset_date"])
        .groupby(["community", "year"], as_index=False)
        .agg(onset_date=("onset_date", "first"), cessation_date=("cessation_date", "first"))
    )
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    onset_table.to_csv(TABLES_DIR / "season_calendar.csv", index=False)

    inventory = {
        "climate_rows": int(len(climate)),
        "climate_communities": sorted(climate["community"].dropna().unique().tolist()),
        "climate_start": str(climate["date"].min().date()),
        "climate_end": str(climate["date"].max().date()),
        "hybrid_rows": int(len(hybrid)),
        "hybrid_2020": int((hybrid["season"] == 2020).sum()),
        "hybrid_2022": int((hybrid["season"] == 2022).sum()),
        "hybrid_rain_days": int(hybrid["farmer_rain_day"].fillna(0).sum()),
        "onset_community_seasons": int(len(onset_table)),
        "median_onset_doy": float(pd.to_datetime(onset_table["onset_date"]).dt.dayofyear.median()) if len(onset_table) else None,
    }
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "inventory.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    grid_rows = (
        climate.groupby("community", as_index=False)[["chirps_grid_latitude", "chirps_grid_longitude"]]
        .first()
        .sort_values("community")
    )
    grid_rows.to_csv(TABLES_DIR / "chirps_grid_cells.csv", index=False)
    return inventory
