from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import test_labels


if __name__ == "__main__":
    test_labels.test_onset_requires_wet_window_and_no_false_start()
    test_labels.test_false_start_is_rejected()
    test_labels.test_cessation_detects_long_dry_spell()
    test_labels.test_future_dry_spell_uses_only_future_days()
    test_labels.test_hk_perfect_and_unskilled()
    test_labels.test_hybrid_lags_stay_inside_community_and_calendar_day()
    test_labels.test_block_bootstrap_runs_on_grouped_rows()
    print("all tests passed")
