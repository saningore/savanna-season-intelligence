from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from savanna_season.paths import FIGURES_DIR


def _save(fig, name: str) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / name, dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_monthly_climatology(panel: pd.DataFrame) -> None:
    monthly = (
        panel.assign(month=panel["date"].dt.month)
        .groupby("month")["chirps_mm"]
        .mean()
    )
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(monthly.index, monthly.values, color="#3d6b4f")
    ax.set_xlabel("Month")
    ax.set_ylabel("Mean CHIRPS rainfall (mm/day)")
    ax.set_title("Northern Ghana community rainfall climatology, 1991-2025")
    ax.set_xticks(range(1, 13))
    _save(fig, "monthly_chirps_climatology.png")


def plot_onset_distribution(panel: pd.DataFrame) -> None:
    onset = (
        panel.dropna(subset=["onset_date"])
        .groupby(["community", "year"], as_index=False)["onset_date"]
        .first()
    )
    onset["doy"] = pd.to_datetime(onset["onset_date"]).dt.dayofyear
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(onset["doy"], bins=18, color="#8a5a2b")
    ax.set_xlabel("Onset day of year")
    ax.set_ylabel("Community-seasons")
    ax.set_title("Estimated rainy-season onset, CHIRPS rule, 1991-2025")
    _save(fig, "onset_day_of_year.png")


def plot_model_comparison(results: pd.DataFrame, name: str, title: str) -> None:
    if results.empty:
        return
    subset = results.copy()
    labels = {
        "rain_next_day": "Next-day rain",
        "dry_spell_ahead": "Dry spell ahead",
        "onset_within_14d": "Onset within 14 days",
        "replant_risk": "Growing-season dry-spell risk",
    }
    model_labels = {
        "climate_logistic": "Logistic",
        "climate_random_forest": "Random forest",
        "climatology": "Climatology",
        "persistence": "Persistence",
    }
    subset["task"] = subset["task"].map(labels).fillna(subset["task"])
    subset["model"] = subset["model"].map(model_labels).fillna(subset["model"])
    pivot = subset.pivot_table(index="model", columns="task", values="hk", aggfunc="max")
    order = [model_labels[key] for key in model_labels if model_labels[key] in pivot.index]
    pivot = pivot.reindex(order)
    fig, ax = plt.subplots(figsize=(10.2, 5.6))
    pivot.plot(kind="bar", ax=ax)
    ax.set_ylabel("Hanssen-Kuipers score")
    ax.set_xlabel("")
    ax.set_title(title)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.legend(title="Task", fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    ax.tick_params(axis="x", labelrotation=0)
    fig.tight_layout()
    _save(fig, name)


def plot_fair_community_comparison(results: pd.DataFrame) -> None:
    subset = results[
        (results["task"] == "rain_same_day")
        & (results["split"] == "trainAug2020_testSepOct2020")
        & (
            results["model"].isin(
                [
                    "scientific_forecast",
                    "farmer_forecast",
                    "scientific_logistic",
                    "scientific_random_forest",
                    "indigenous_logistic",
                    "indigenous_random_forest",
                    "hybrid_logistic",
                    "hybrid_random_forest",
                ]
            )
        )
    ].copy()
    if subset.empty:
        return
    labels = {
        "scientific_forecast": "Scientific rule",
        "farmer_forecast": "Farmer forecast",
        "scientific_logistic": "Scientific logistic",
        "scientific_random_forest": "Scientific forest",
        "indigenous_logistic": "Indicator logistic",
        "indigenous_random_forest": "Indicator forest",
        "hybrid_logistic": "Hybrid logistic",
        "hybrid_random_forest": "Hybrid forest",
    }
    order = list(labels)
    subset["model"] = pd.Categorical(subset["model"], order, ordered=True)
    subset = subset.sort_values("model")
    fig, ax = plt.subplots(figsize=(8.2, 5.4))
    names = [labels[name] for name in subset["model"]]
    ax.barh(names[::-1], subset["hk"].to_numpy()[::-1], color="#1f4e79")
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Hanssen-Kuipers score")
    ax.set_title("Same-day rain, August 2020 train / September-October 2020 test")
    _save(fig, "hybrid_hk_comparison.png")


def plot_reliability(predictions: pd.DataFrame, task: str, model: str, name: str) -> None:
    subset = predictions[(predictions["task"] == task) & (predictions["model"] == model)]
    if subset.empty:
        return
    bins = pd.cut(subset["y_prob"], bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0], include_lowest=True)
    grouped = subset.groupby(bins, observed=False).agg(pred=("y_prob", "mean"), obs=("y_true", "mean"), n=("y_true", "size"))
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], linestyle="--", color="grey")
    ax.plot(grouped["pred"], grouped["obs"], marker="o", color="#1f4e79")
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Observed frequency")
    ax.set_title(f"Reliability: {model} / {task}")
    _save(fig, name)
