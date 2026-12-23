import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from savanna_season.labels import detect_cessation, detect_onset, future_max_dry_spell
from savanna_season.metrics import hanssen_kuipers


def test_onset_requires_wet_window_and_no_false_start():
    dates = pd.date_range("2020-03-01", periods=50, freq="D")
    rain = pd.Series([0.0] * 50)
    rain.iloc[10:13] = [8.0, 7.0, 6.0]
    rain.iloc[13:45] = 2.0
    onset = detect_onset(dates, rain, 2020, "03-01", "07-15", 3, 20.0, 30, 7, 1.0)
    assert onset == pd.Timestamp("2020-03-11")


def test_false_start_is_rejected():
    dates = pd.date_range("2020-03-01", periods=60, freq="D")
    rain = pd.Series([0.0] * 60)
    rain.iloc[5:8] = [10.0, 10.0, 5.0]
    rain.iloc[20:23] = [9.0, 8.0, 7.0]
    rain.iloc[23:55] = 3.0
    onset = detect_onset(dates, rain, 2020, "03-01", "07-15", 3, 20.0, 30, 7, 1.0)
    assert onset == pd.Timestamp("2020-03-21")


def test_cessation_detects_long_dry_spell():
    dates = pd.date_range("2020-09-01", periods=40, freq="D")
    rain = pd.Series([4.0] * 10 + [0.0] * 30)
    cessation = detect_cessation(dates, rain, 2020, "09-01", 15, 1.0)
    assert cessation == pd.Timestamp("2020-09-11")


def test_future_dry_spell_uses_only_future_days():
    is_dry = pd.Series([1, 1, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0])
    future = future_max_dry_spell(is_dry, horizon=5)
    assert future.iloc[2] == 5


def test_hk_perfect_and_unskilled():
    assert hanssen_kuipers([1, 0, 1, 0], [1, 0, 1, 0]) == 1
    assert hanssen_kuipers([1, 0, 1, 0], [0, 1, 0, 1]) == -1


def test_threshold_search_can_leave_the_old_boundary():
    from savanna_season.models import choose_threshold

    y_true = [0, 0, 0, 0, 1, 1, 1, 1]
    y_prob = [0.05, 0.08, 0.10, 0.12, 0.18, 0.22, 0.30, 0.40]
    narrow = choose_threshold(y_true, y_prob, low=0.2, high=0.8, n_steps=25)
    wide = choose_threshold(y_true, y_prob, low=0.02, high=0.98, n_steps=49)
    assert narrow == 0.2
    assert wide < 0.2


def test_hybrid_lags_stay_inside_community_and_calendar_day():
    from savanna_season.features import add_hybrid_features

    frame = pd.DataFrame(
        {
            "community": ["a", "a", "b"],
            "date": pd.to_datetime(["2022-08-01", "2022-08-03", "2022-08-02"]),
            "farmer_rain_mm": [4.0, 0.0, 9.0],
            "farmer_rain_day": [1.0, 0.0, 1.0],
            "chirps_mm": [1.0, 0.0, 2.0],
            "soil_moisture_0_to_7cm_mean": [0.1, 0.1, 0.2],
            "PRECTOTCORR": [1.0, 0.0, 2.0],
        }
    )
    featured = add_hybrid_features(frame)
    row_a = featured[(featured["community"] == "a") & (featured["date"] == "2022-08-03")].iloc[0]
    row_b = featured[featured["community"] == "b"].iloc[0]
    assert pd.isna(row_a["farmer_rain_lag1"])
    assert pd.isna(row_b["farmer_rain_lag1"])
    assert pd.isna(row_a["rain_next_day"])


def test_block_bootstrap_runs_on_grouped_rows():
    from savanna_season.metrics import block_bootstrap_interval

    low, high = block_bootstrap_interval(
        [1, 0, 1, 0, 1, 0],
        [1, 0, 1, 0, 0, 0],
        [0.9, 0.1, 0.8, 0.2, 0.4, 0.3],
        ["s1", "s1", "s1", "s2", "s2", "s2"],
        "hk",
        n_boot=50,
    )
    assert low <= high
