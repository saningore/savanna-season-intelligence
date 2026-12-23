from __future__ import annotations

import json

import numpy as np
import pandas as pd

from savanna_season.features import (
    CLIMATE_FEATURES,
    HYBRID_CLIMATE_FEATURES,
    INDIGENOUS_FEATURES,
    SCIENTIFIC_FEATURES,
)
from savanna_season.metrics import (
    block_bootstrap_interval,
    classification_report,
    date_blocks,
    hanssen_kuipers,
    paired_block_delta,
)
from savanna_season.models import (
    choose_threshold,
    fit_calibrated,
    make_forest,
    make_logistic,
    make_voting,
    predict_proba,
    time_ordered_calibration,
)
from savanna_season.paths import PROCESSED_DIR, TABLES_DIR


def _score_row(task: str, model_name: str, split: str, y_true, y_pred, y_prob, blocks, seed: int) -> dict:
    report = classification_report(y_true, y_pred, y_prob)
    low, high = block_bootstrap_interval(y_true, y_pred, y_prob, blocks, "hk", seed=seed)
    report.update(
        {
            "task": task,
            "model": model_name,
            "split": split,
            "hk_ci_low": low,
            "hk_ci_high": high,
            "n_blocks": float(len(pd.unique(blocks))),
        }
    )
    return report


def evaluate_rule(task: str, model_name: str, split: str, y_true, y_pred, blocks, seed: int) -> dict:
    y_pred = np.asarray(y_pred).astype(int)
    y_prob = y_pred.astype(float)
    return _score_row(task, model_name, split, y_true, y_pred, y_prob, blocks, seed)


def evaluate_probabilistic(
    task: str,
    model_name: str,
    split: str,
    model,
    x_valid,
    y_valid,
    x_test,
    y_test,
    blocks,
    seed: int,
    threshold_low: float = 0.2,
    threshold_high: float = 0.8,
    threshold_steps: int = 25,
) -> tuple[dict, np.ndarray, float, float]:
    valid_prob = predict_proba(model, x_valid)
    threshold = choose_threshold(
        np.asarray(y_valid),
        valid_prob,
        low=threshold_low,
        high=threshold_high,
        n_steps=threshold_steps,
    )
    valid_pred = (valid_prob >= threshold).astype(int)
    valid_hk = classification_report(np.asarray(y_valid), valid_pred, valid_prob)["hk"]
    test_prob = predict_proba(model, x_test)
    test_pred = (test_prob >= threshold).astype(int)
    row = _score_row(task, model_name, split, y_test, test_pred, test_prob, blocks, seed)
    row["threshold"] = threshold
    row["threshold_at_boundary"] = int(
        threshold <= threshold_low + 1e-12 or threshold >= threshold_high - 1e-12
    )
    row["validation_hk"] = valid_hk
    return row, test_prob, threshold, valid_hk


def climate_masks(panel: pd.DataFrame, config: dict) -> dict[str, pd.Series]:
    year = panel["date"].dt.year
    return {
        "train": year <= config["splits"]["climate_train_end_year"],
        "threshold": (year > config["splits"]["climate_train_end_year"])
        & (year <= config["splits"]["climate_threshold_end_year"]),
        "select": (year > config["splits"]["climate_threshold_end_year"])
        & (year <= config["splits"]["climate_valid_end_year"]),
        "valid": (year > config["splits"]["climate_train_end_year"])
        & (year <= config["splits"]["climate_valid_end_year"]),
        "test": (year > config["splits"]["climate_valid_end_year"])
        & (year <= config["splits"]["climate_test_end_year"]),
    }


def _community_year_groups(frame: pd.DataFrame) -> np.ndarray:
    return (frame["community"].astype(str) + "-" + frame["date"].dt.year.astype(str)).to_numpy()


def _climate_blocks(frame: pd.DataFrame) -> np.ndarray:
    return (frame["community"].astype(str) + "-" + frame["date"].dt.year.astype(str)).to_numpy()


def _prediction_frame(frame: pd.DataFrame, task: str, split: str, model: str, y_true, y_prob, y_pred) -> pd.DataFrame:
    pred = frame[["community", "date"]].copy()
    if "season" in frame.columns:
        pred["season"] = frame["season"].to_numpy()
    pred["task"] = task
    pred["split"] = split
    pred["model"] = model
    pred["y_true"] = np.asarray(y_true)
    pred["y_prob"] = np.asarray(y_prob)
    pred["y_pred"] = np.asarray(y_pred)
    return pred


def run_climate_experiments(
    panel: pd.DataFrame,
    config: dict,
    threshold_low: float = 0.2,
    threshold_high: float = 0.8,
    threshold_steps: int = 25,
    output_stem: str = "climate",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    seed = int(config["seed"])
    masks = climate_masks(panel, config)
    tasks = {
        "rain_next_day": panel["rain_next_day"].notna(),
        "dry_spell_ahead": panel["dry_spell_ahead"].notna(),
        "onset_within_14d": panel["onset_within_14d"].notna()
        & panel["date"].dt.month.between(3, 6)
        & (panel["date"] < panel["onset_date"]),
        "replant_risk": panel["replant_risk"].notna(),
    }
    rows = []
    prediction_frames = []
    paired_rows = []
    selection_rows = []
    reconciliation = []
    for task, task_mask in tasks.items():
        target = "replant_risk" if task == "replant_risk" else task
        train = panel[masks["train"] & task_mask]
        threshold_frame = panel[masks["threshold"] & task_mask]
        select = panel[masks["select"] & task_mask]
        valid = panel[masks["valid"] & task_mask]
        test = panel[masks["test"] & task_mask]
        reconciliation.append(
            {
                "task": task,
                "panel_rows": int(len(panel)),
                "test_calendar_rows": int(masks["test"].sum()),
                "train_rows": int(len(train)),
                "threshold_rows": int(len(threshold_frame)),
                "selection_rows": int(len(select)),
                "valid_rows": int(len(valid)),
                "test_rows": int(len(test)),
            }
        )
        if min(len(train), len(threshold_frame), len(select), len(test)) < 30:
            continue
        y_train = train[target].astype(int)
        y_threshold = threshold_frame[target].astype(int)
        y_select = select[target].astype(int)
        y_valid = valid[target].astype(int)
        y_test = test[target].astype(int)
        blocks = _climate_blocks(test)

        persistence = (test["chirps_lag1"].fillna(0) >= config["rain_day_mm"]).astype(int)
        if task != "rain_next_day":
            persistence = (test["dry_streak_lag1"].fillna(0) >= 3).astype(int)
        rows.append(evaluate_rule(task, "persistence", "test_2020_2025", y_test, persistence, blocks, seed))
        prediction_frames.append(
            _prediction_frame(test, task, "test_2020_2025", "persistence", y_test, persistence, persistence)
        )

        clim = (
            train.groupby([train["community"], train["date"].dt.month])[target]
            .mean()
            .rename("clim_prob")
            .reset_index()
            .rename(columns={"date": "month"})
        )
        test_clim = test.copy()
        test_clim["month"] = test_clim["date"].dt.month
        test_clim = test_clim.merge(clim, on=["community", "month"], how="left")
        clim_prob = test_clim["clim_prob"].fillna(y_train.mean()).to_numpy()
        threshold_clim = (
            threshold_frame.assign(month=threshold_frame["date"].dt.month)
            .merge(clim, on=["community", "month"], how="left")["clim_prob"]
            .fillna(y_train.mean())
            .to_numpy()
        )
        clim_threshold = choose_threshold(
            y_threshold.to_numpy(),
            threshold_clim,
            low=threshold_low,
            high=threshold_high,
            n_steps=threshold_steps,
        )
        clim_pred = (clim_prob >= clim_threshold).astype(int)
        clim_row = _score_row(task, "climatology", "test_2020_2025", y_test, clim_pred, clim_prob, blocks, seed)
        clim_row["threshold"] = clim_threshold
        clim_row["threshold_at_boundary"] = int(
            clim_threshold <= threshold_low + 1e-12 or clim_threshold >= threshold_high - 1e-12
        )
        rows.append(clim_row)
        prediction_frames.append(
            _prediction_frame(test, task, "test_2020_2025", "climatology", y_test, clim_prob, clim_pred)
        )

        learned = {}
        for name, factory in [("logistic", make_logistic), ("random_forest", make_forest)]:
            model = fit_calibrated(
                factory(seed),
                train[CLIMATE_FEATURES],
                y_train,
                seed,
                groups=_community_year_groups(train),
            )
            threshold_prob = predict_proba(model, threshold_frame[CLIMATE_FEATURES])
            threshold = choose_threshold(
                y_threshold.to_numpy(),
                threshold_prob,
                low=threshold_low,
                high=threshold_high,
                n_steps=threshold_steps,
            )
            select_prob = predict_proba(model, select[CLIMATE_FEATURES])
            select_pred = (select_prob >= threshold).astype(int)
            select_report = classification_report(y_select.to_numpy(), select_pred, select_prob)
            test_prob = predict_proba(model, test[CLIMATE_FEATURES])
            test_pred = (test_prob >= threshold).astype(int)
            row = _score_row(task, f"climate_{name}", "test_2020_2025", y_test, test_pred, test_prob, blocks, seed)
            row["threshold"] = threshold
            row["threshold_at_boundary"] = int(
                threshold <= threshold_low + 1e-12 or threshold >= threshold_high - 1e-12
            )
            row["selection_hk"] = select_report["hk"]
            row["selection_brier"] = select_report["brier"]
            row["selection_roc_auc"] = select_report["roc_auc"]
            valid_hk = select_report["hk"]
            rows.append(row)
            test_pred = (test_prob >= threshold).astype(int)
            prediction_frames.append(
                _prediction_frame(test, task, "test_2020_2025", f"climate_{name}", y_test, test_prob, test_pred)
            )
            learned[name] = {
                "validation_hk": valid_hk,
                "selection_brier": select_report["brier"],
                "selection_roc_auc": select_report["roc_auc"],
                "threshold": threshold,
                "test_pred": test_pred,
                "test_prob": test_prob,
            }

        selected = max(learned, key=lambda name: learned[name]["validation_hk"])
        selection_rows.append(
            {
                "task": task,
                "selected_model": f"climate_{selected}",
                "logistic_selection_hk": learned["logistic"]["validation_hk"],
                "random_forest_selection_hk": learned["random_forest"]["validation_hk"],
                "logistic_selection_brier": learned["logistic"]["selection_brier"],
                "random_forest_selection_brier": learned["random_forest"]["selection_brier"],
                "logistic_selection_roc_auc": learned["logistic"]["selection_roc_auc"],
                "random_forest_selection_roc_auc": learned["random_forest"]["selection_roc_auc"],
                "logistic_threshold": learned["logistic"]["threshold"],
                "random_forest_threshold": learned["random_forest"]["threshold"],
                "selection_rule": (
                    f"threshold maximised Hanssen-Kuipers on 2016-2017 "
                    f"in [{threshold_low:.2f}, {threshold_high:.2f}] with {threshold_steps} steps; "
                    "model family chosen by higher Hanssen-Kuipers on 2018-2019"
                ),
                "threshold_low": threshold_low,
                "threshold_high": threshold_high,
                "threshold_steps": threshold_steps,
            }
        )
        delta = paired_block_delta(
            y_test,
            learned[selected]["test_pred"],
            learned[selected]["test_prob"],
            clim_pred,
            clim_prob,
            blocks,
            seed=seed,
        )
        delta.update({"task": task, "model": f"climate_{selected}", "baseline": "climatology"})
        paired_rows.append(delta)

    results = pd.DataFrame(rows)
    predictions = pd.concat(prediction_frames, ignore_index=True) if prediction_frames else pd.DataFrame()
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    results.to_csv(TABLES_DIR / f"{output_stem}_results.csv", index=False)
    predictions.to_csv(TABLES_DIR / f"{output_stem}_predictions.csv", index=False)
    pd.DataFrame(paired_rows).to_csv(TABLES_DIR / f"{output_stem}_paired_vs_climatology.csv", index=False)
    pd.DataFrame(selection_rows).to_csv(TABLES_DIR / f"{output_stem}_model_selection.csv", index=False)
    if output_stem == "climate":
        pd.DataFrame(reconciliation).to_csv(TABLES_DIR / "sample_reconciliation.csv", index=False)
    return results, predictions


def _hybrid_feature_sets() -> dict[str, list[str]]:
    return {
        "scientific": SCIENTIFIC_FEATURES,
        "indigenous": INDIGENOUS_FEATURES,
        "satellite": HYBRID_CLIMATE_FEATURES,
        "hybrid": SCIENTIFIC_FEATURES + INDIGENOUS_FEATURES + HYBRID_CLIMATE_FEATURES,
    }


def run_hybrid_experiments(hybrid: pd.DataFrame, config: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    seed = int(config["seed"])
    rows = []
    prediction_frames = []
    tasks = {
        "rain_same_day": hybrid["rain_same_day"].notna(),
        "rain_next_day": hybrid["rain_next_day"].notna(),
        "dry_spell_ahead": hybrid["dry_spell_ahead"].notna(),
    }
    splits = {
        "train2020_test2022": (hybrid["season"] == 2020, hybrid["season"] == 2022),
        "trainAug2020_testSepOct2020": (
            (hybrid["season"] == 2020) & (hybrid["date"].dt.month == 8),
            (hybrid["season"] == 2020) & (hybrid["date"].dt.month.isin([9, 10])),
        ),
    }
    feature_sets = _hybrid_feature_sets()
    for task, task_mask in tasks.items():
        target = task
        for split_name, (train_mask, test_mask) in splits.items():
            train = hybrid[train_mask & task_mask].copy()
            test = hybrid[test_mask & task_mask].copy()
            if len(train) < 20 or len(test) < 8:
                continue
            y_train = train[target].astype(int)
            y_test = test[target].astype(int)
            if y_train.nunique() < 2 or y_test.nunique() < 2:
                continue
            blocks = date_blocks(test["date"].to_numpy(), block_days=7)

            if task == "rain_same_day":
                rows.append(
                    evaluate_rule(task, "scientific_forecast", split_name, y_test, test["scientific_rain"], blocks, seed)
                )
                rows.append(
                    evaluate_rule(task, "farmer_forecast", split_name, y_test, test["farmer_forecast_rain"], blocks, seed)
                )
            persistence = (test["farmer_rain_lag1"].fillna(0) > 0).astype(int)
            rows.append(evaluate_rule(task, "persistence", split_name, y_test, persistence, blocks, seed))

            if len(train) >= 24:
                valid = train.sample(frac=0.25, random_state=seed)
                train_fit = train.drop(index=valid.index)
            else:
                valid = train
                train_fit = train
            if train_fit[target].nunique() < 2 or valid[target].nunique() < 2:
                train_fit = train
                valid = train

            for set_name, features in feature_sets.items():
                for model_name, factory in [("logistic", make_logistic), ("random_forest", make_forest), ("voting", make_voting)]:
                    ordered = train_fit.sort_values("date")
                    model = fit_calibrated(
                        factory(seed),
                        ordered[features],
                        ordered[target].astype(int),
                        seed,
                        cv=time_ordered_calibration(),
                    )
                    row, test_prob, threshold, valid_hk = evaluate_probabilistic(
                        task,
                        f"{set_name}_{model_name}",
                        split_name,
                        model,
                        valid[features],
                        valid[target].astype(int),
                        test[features],
                        y_test,
                        blocks,
                        seed,
                    )
                    row["train_fit_n"] = int(len(train_fit))
                    row["threshold_n"] = int(len(valid))
                    rows.append(row)
                    pred = test[["date", "community", "season"]].copy()
                    pred["task"] = task
                    pred["split"] = split_name
                    pred["model"] = f"{set_name}_{model_name}"
                    pred["y_true"] = y_test.to_numpy()
                    pred["y_prob"] = test_prob
                    pred["y_pred"] = (test_prob >= threshold).astype(int)
                    prediction_frames.append(pred)

    results = pd.DataFrame(rows)
    predictions = pd.concat(prediction_frames, ignore_index=True) if prediction_frames else pd.DataFrame()
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    results.to_csv(TABLES_DIR / "hybrid_results.csv", index=False)
    predictions.to_csv(TABLES_DIR / "hybrid_predictions.csv", index=False)
    write_community_block_sensitivity(predictions, seed)
    return results, predictions


def write_community_block_sensitivity(predictions: pd.DataFrame, seed: int) -> None:
    if predictions.empty:
        return
    rows = []
    subset = predictions[
        (predictions["task"] == "rain_same_day")
        & (predictions["split"] == "trainAug2020_testSepOct2020")
    ].copy()
    hybrid = pd.read_csv(PROCESSED_DIR / "hybrid_features.csv", parse_dates=["date"])
    test = hybrid[
        (hybrid["season"] == 2020)
        & (hybrid["date"].dt.month.isin([9, 10]))
        & hybrid["rain_same_day"].notna()
    ].sort_values("date")
    rule_frames = []
    for model_name, column in [("scientific_forecast", "scientific_rain"), ("farmer_forecast", "farmer_forecast_rain")]:
        rule = test[["date"]].copy()
        rule["model"] = model_name
        rule["y_true"] = test["rain_same_day"].astype(int).to_numpy()
        rule["y_pred"] = test[column].astype(int).to_numpy()
        rule["y_prob"] = rule["y_pred"].astype(float)
        rule_frames.append(rule)
    subset = pd.concat([subset, *rule_frames], ignore_index=True)
    for block_days in (7, 14, 21):
        for model_name, frame in subset.groupby("model"):
            frame = frame.sort_values("date")
            blocks = date_blocks(pd.to_datetime(frame["date"]).to_numpy(), block_days=block_days)
            low, high = block_bootstrap_interval(
                frame["y_true"].to_numpy(),
                frame["y_pred"].to_numpy(),
                frame["y_prob"].to_numpy(),
                blocks,
                "hk",
                seed=seed,
            )
            rows.append(
                {
                    "task": "rain_same_day",
                    "split": "trainAug2020_testSepOct2020",
                    "model": model_name,
                    "block_days": block_days,
                    "n": int(len(frame)),
                    "n_blocks": int(len(pd.unique(blocks))),
                    "hk": float(hanssen_kuipers(frame["y_true"].to_numpy(), frame["y_pred"].to_numpy())),
                    "hk_ci_low": low,
                    "hk_ci_high": high,
                }
            )
    pd.DataFrame(rows).to_csv(TABLES_DIR / "community_block_sensitivity.csv", index=False)


def write_summary(climate_results: pd.DataFrame, hybrid_results: pd.DataFrame) -> None:
    summary = {
        "climate_selected": {},
        "hybrid_same_day_sep_oct": {},
    }
    selection_path = TABLES_DIR / "climate_model_selection.csv"
    if selection_path.exists() and not climate_results.empty:
        selection = pd.read_csv(selection_path)
        for _, selected in selection.iterrows():
            match = climate_results[
                (climate_results["task"] == selected["task"])
                & (climate_results["model"] == selected["selected_model"])
            ]
            if not match.empty:
                summary["climate_selected"][selected["task"]] = match.iloc[0].to_dict()
    if not hybrid_results.empty:
        subset = hybrid_results[
            (hybrid_results["task"] == "rain_same_day")
            & (hybrid_results["split"] == "trainAug2020_testSepOct2020")
        ]
        for _, row in subset.iterrows():
            summary["hybrid_same_day_sep_oct"][row["model"]] = row.to_dict()
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    (TABLES_DIR / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
