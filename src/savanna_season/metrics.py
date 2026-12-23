from __future__ import annotations

import numpy as np
from sklearn.metrics import brier_score_loss, roc_auc_score


def contingency(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    hits = float(np.sum((y_true == 1) & (y_pred == 1)))
    misses = float(np.sum((y_true == 1) & (y_pred == 0)))
    false_alarms = float(np.sum((y_true == 0) & (y_pred == 1)))
    correct_negatives = float(np.sum((y_true == 0) & (y_pred == 0)))
    return {
        "hits": hits,
        "misses": misses,
        "false_alarms": false_alarms,
        "correct_negatives": correct_negatives,
    }


def hanssen_kuipers(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    counts = contingency(y_true, y_pred)
    hits, misses = counts["hits"], counts["misses"]
    false_alarms, correct_negatives = counts["false_alarms"], counts["correct_negatives"]
    denom = (hits + misses) * (false_alarms + correct_negatives)
    if denom == 0:
        return float("nan")
    return (hits * correct_negatives - false_alarms * misses) / denom


def classification_report(y_true, y_pred, y_prob=None) -> dict[str, float]:
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    counts = contingency(y_true, y_pred)
    hits, misses = counts["hits"], counts["misses"]
    false_alarms, correct_negatives = counts["false_alarms"], counts["correct_negatives"]
    total = max(len(y_true), 1)
    hit_rate = hits / (hits + misses) if (hits + misses) else float("nan")
    false_alarm_rate = false_alarms / (false_alarms + correct_negatives) if (false_alarms + correct_negatives) else float("nan")
    report = {
        "n": float(len(y_true)),
        "prevalence": float(np.mean(y_true)) if len(y_true) else float("nan"),
        "accuracy": float(np.mean(y_true == y_pred)) if len(y_true) else float("nan"),
        "balanced_accuracy": float(np.nanmean([hit_rate, 1 - false_alarm_rate])),
        "hit_rate": float(hit_rate),
        "false_alarm_rate": float(false_alarm_rate),
        "hk": float(hanssen_kuipers(y_true, y_pred)),
        "hits": counts["hits"],
        "misses": counts["misses"],
        "false_alarms": counts["false_alarms"],
        "correct_negatives": counts["correct_negatives"],
        "positive_rate": float(np.mean(y_pred)) if len(y_pred) else float("nan"),
        "n_total_check": float(total),
    }
    if y_prob is not None and len(np.unique(y_true)) > 1:
        report["brier"] = float(brier_score_loss(y_true, y_prob))
        report["roc_auc"] = float(roc_auc_score(y_true, y_prob))
        prevalence = float(np.mean(y_true))
        climatology_brier = prevalence * (1.0 - prevalence)
        report["brier_skill_sample"] = (
            float("nan") if climatology_brier == 0 else 1.0 - report["brier"] / climatology_brier
        )
    else:
        report["brier"] = float("nan")
        report["roc_auc"] = float("nan")
    return report


def bootstrap_interval(y_true, y_pred, y_prob, metric: str, seed: int = 42, n_boot: int = 400) -> tuple[float, float]:
    """Row bootstrap retained only for unit checks. Reported intervals use block_bootstrap_interval."""
    rng = np.random.default_rng(seed)
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    y_prob = None if y_prob is None else np.asarray(y_prob)
    scores = []
    n = len(y_true)
    if n == 0:
        return float("nan"), float("nan")
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        report = classification_report(y_true[idx], y_pred[idx], None if y_prob is None else y_prob[idx])
        scores.append(report[metric])
    scores = np.asarray(scores, dtype=float)
    scores = scores[np.isfinite(scores)]
    if len(scores) == 0:
        return float("nan"), float("nan")
    return float(np.quantile(scores, 0.025)), float(np.quantile(scores, 0.975))


def _block_indices(blocks) -> list[np.ndarray]:
    blocks = np.asarray(blocks)
    ordered = []
    seen = {}
    for i, block in enumerate(blocks):
        key = str(block)
        if key not in seen:
            seen[key] = len(ordered)
            ordered.append([])
        ordered[seen[key]].append(i)
    return [np.asarray(idx, dtype=int) for idx in ordered]


def block_bootstrap_interval(
    y_true,
    y_pred,
    y_prob,
    blocks,
    metric: str,
    seed: int = 42,
    n_boot: int = 400,
) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    y_prob = None if y_prob is None else np.asarray(y_prob)
    groups = _block_indices(blocks)
    if not groups:
        return float("nan"), float("nan")
    scores = []
    n_groups = len(groups)
    for _ in range(n_boot):
        chosen = rng.integers(0, n_groups, n_groups)
        idx = np.concatenate([groups[i] for i in chosen])
        report = classification_report(y_true[idx], y_pred[idx], None if y_prob is None else y_prob[idx])
        scores.append(report[metric])
    scores = np.asarray(scores, dtype=float)
    scores = scores[np.isfinite(scores)]
    if len(scores) == 0:
        return float("nan"), float("nan")
    return float(np.quantile(scores, 0.025)), float(np.quantile(scores, 0.975))


def paired_block_delta(
    y_true,
    model_pred,
    model_prob,
    baseline_pred,
    baseline_prob,
    blocks,
    seed: int = 42,
    n_boot: int = 400,
) -> dict[str, float]:
    """Paired block-bootstrap differences. Positive delta means the model is better."""
    y_true = np.asarray(y_true)
    model_pred = np.asarray(model_pred)
    model_prob = np.asarray(model_prob)
    baseline_pred = np.asarray(baseline_pred)
    baseline_prob = np.asarray(baseline_prob)
    model = classification_report(y_true, model_pred, model_prob)
    baseline = classification_report(y_true, baseline_pred, baseline_prob)
    delta_hk = model["hk"] - baseline["hk"]
    delta_brier = baseline["brier"] - model["brier"]

    rng = np.random.default_rng(seed)
    groups = _block_indices(blocks)
    hk_draws = []
    brier_draws = []
    n_groups = len(groups)
    for _ in range(n_boot):
        chosen = rng.integers(0, n_groups, n_groups)
        idx = np.concatenate([groups[i] for i in chosen])
        model_report = classification_report(y_true[idx], model_pred[idx], model_prob[idx])
        baseline_report = classification_report(y_true[idx], baseline_pred[idx], baseline_prob[idx])
        hk_draws.append(model_report["hk"] - baseline_report["hk"])
        brier_draws.append(baseline_report["brier"] - model_report["brier"])
    hk_draws = np.asarray(hk_draws, dtype=float)
    brier_draws = np.asarray(brier_draws, dtype=float)
    hk_draws = hk_draws[np.isfinite(hk_draws)]
    brier_draws = brier_draws[np.isfinite(brier_draws)]
    return {
        "delta_hk": float(delta_hk),
        "delta_hk_low": float(np.quantile(hk_draws, 0.025)) if len(hk_draws) else float("nan"),
        "delta_hk_high": float(np.quantile(hk_draws, 0.975)) if len(hk_draws) else float("nan"),
        "delta_brier": float(delta_brier),
        "delta_brier_low": float(np.quantile(brier_draws, 0.025)) if len(brier_draws) else float("nan"),
        "delta_brier_high": float(np.quantile(brier_draws, 0.975)) if len(brier_draws) else float("nan"),
        "n_blocks": float(n_groups),
    }


def date_blocks(dates, block_days: int = 7):
    dates = np.asarray(dates)
    if len(dates) == 0:
        return np.asarray([])
    origin = dates.min()
    offsets = (dates - origin).astype("timedelta64[D]").astype(int)
    return offsets // block_days
