"""Re-score climate models with a wider 0.02-0.98 threshold search.

The primary tables keep the pre-specified 0.20-0.80 search. This script writes
separate sensitivity tables and does not replace the reported scores.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from savanna_season.config import load_config
from savanna_season.evaluate import run_climate_experiments
from savanna_season.paths import PROCESSED_DIR, TABLES_DIR


if __name__ == "__main__":
    config = load_config()
    climate = pd.read_csv(
        PROCESSED_DIR / "climate_labelled.csv",
        parse_dates=["date", "onset_date", "cessation_date"],
    )
    results, _ = run_climate_experiments(
        climate,
        config,
        threshold_low=0.02,
        threshold_high=0.98,
        threshold_steps=49,
        output_stem="climate_threshold_sensitivity",
    )
    print(results[["task", "model", "hk", "threshold", "threshold_at_boundary", "brier", "roc_auc"]].to_string(index=False))
    print(TABLES_DIR / "climate_threshold_sensitivity_results.csv")
