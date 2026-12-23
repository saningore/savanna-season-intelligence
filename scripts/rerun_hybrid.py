from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from savanna_season.config import load_config
from savanna_season.evaluate import run_hybrid_experiments, write_summary
from savanna_season.features import add_hybrid_features
from savanna_season.paths import PROCESSED_DIR, TABLES_DIR
from savanna_season.plots import plot_model_comparison, plot_reliability
from savanna_season.preprocess import build_hybrid_table


if __name__ == "__main__":
    config = load_config()
    climate = pd.read_csv(PROCESSED_DIR / "climate_labelled.csv", parse_dates=["date", "onset_date", "cessation_date"])
    hybrid = add_hybrid_features(build_hybrid_table(climate))
    hybrid.to_csv(PROCESSED_DIR / "hybrid_features.csv", index=False)
    hybrid_results, hybrid_predictions = run_hybrid_experiments(hybrid, config)
    climate_results = pd.read_csv(TABLES_DIR / "climate_results.csv")
    write_summary(climate_results, hybrid_results)
    plot_model_comparison(hybrid_results, "hybrid_hk_comparison.png", "Hybrid models, train 2020 / test 2022")
    if not hybrid_predictions.empty:
        plot_reliability(
            hybrid_predictions[hybrid_predictions["split"] == "train2020_test2022"],
            "rain_same_day",
            "hybrid_random_forest",
            "reliability_hybrid_rain.png",
        )
    print(hybrid.loc[hybrid["season"] == 2022, ["date", "community", "farmer_forecast", "farmer_rain_mm"]].to_string(index=False))
