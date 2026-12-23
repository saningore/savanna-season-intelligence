from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def make_logistic(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "model",
                LogisticRegression(
                    max_iter=2000,
                    class_weight="balanced",
                    random_state=seed,
                ),
            ),
        ]
    )


def make_forest(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            (
                "model",
                RandomForestClassifier(
                    n_estimators=400,
                    max_depth=6,
                    min_samples_leaf=3,
                    class_weight="balanced_subsample",
                    random_state=seed,
                    n_jobs=-1,
                ),
            ),
        ]
    )


def make_voting(seed: int) -> Pipeline:
    forest = RandomForestClassifier(
        n_estimators=300,
        max_depth=6,
        min_samples_leaf=3,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=-1,
    )
    logistic = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=seed)
    voter = VotingClassifier(
        estimators=[("rf", forest), ("lr", logistic)],
        voting="soft",
    )
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", voter),
        ]
    )


def fit_calibrated(
    estimator: Pipeline,
    x_train: pd.DataFrame,
    y_train: pd.Series,
    seed: int,
    groups=None,
    cv=None,
):
    positives = int(y_train.sum())
    negatives = int(len(y_train) - positives)
    if min(positives, negatives) < 3 or len(y_train) < 18:
        estimator.fit(x_train, y_train)
        return estimator
    method = "isotonic" if positives >= 12 and negatives >= 12 else "sigmoid"
    try:
        if groups is not None and pd.Series(groups).nunique() >= 3:
            splitter = GroupKFold(n_splits=3)
            calibrated = CalibratedClassifierCV(estimator, method=method, cv=splitter)
            calibrated.fit(x_train, y_train, groups=groups)
            return calibrated
        if cv is not None:
            calibrated = CalibratedClassifierCV(estimator, method=method, cv=cv)
            calibrated.fit(x_train, y_train)
            return calibrated
        folds = 3 if min(positives, negatives) >= 3 else 2
        calibrated = CalibratedClassifierCV(estimator, method=method, cv=folds)
        calibrated.fit(x_train, y_train)
        return calibrated
    except ValueError:
        estimator.fit(x_train, y_train)
        return estimator


def time_ordered_calibration():
    return TimeSeriesSplit(n_splits=3)


def predict_proba(model, features: pd.DataFrame) -> np.ndarray:
    if hasattr(model, "predict_proba"):
        return model.predict_proba(features)[:, 1]
    raise TypeError("Model does not expose predict_proba")


def choose_threshold(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    low: float = 0.2,
    high: float = 0.8,
    n_steps: int = 25,
) -> float:
    best_threshold = 0.5
    best_score = -np.inf
    for threshold in np.linspace(low, high, n_steps):
        pred = (y_prob >= threshold).astype(int)
        hits = np.sum((y_true == 1) & (pred == 1))
        misses = np.sum((y_true == 1) & (pred == 0))
        false_alarms = np.sum((y_true == 0) & (pred == 1))
        correct_negatives = np.sum((y_true == 0) & (pred == 0))
        denom = (hits + misses) * (false_alarms + correct_negatives)
        score = 0.0 if denom == 0 else (hits * correct_negatives - false_alarms * misses) / denom
        if score > best_score:
            best_score = score
            best_threshold = float(threshold)
    return best_threshold
