"""Salary model: ridge regression on log salary, scored against a country-median baseline.

Print the metrics for a survey file with:  python -m app.model path/to/survey_results_public.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, median_absolute_error, r2_score
from sklearn.model_selection import KFold, train_test_split
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder

from . import analysis

CATEGORICAL = ["country", "dev_type", "remote", "employment", "seniority", "org_size", "education"]
FEATURES = CATEGORICAL + ["years"]
MIN_CATEGORY = 20  # rarer countries, roles, etc. share one "infrequent" bucket
TEST_SIZE = 0.2
SEED = 0


def _years_curve(years: np.ndarray) -> np.ndarray:
    """Pay rises fast early in a career and flattens later, so give the linear model a curve to fit."""
    return np.c_[years, np.log1p(years), years ** 2 / 100]


def features(df: pd.DataFrame) -> pd.DataFrame:
    X = df.reindex(columns=FEATURES)
    X[CATEGORICAL] = X[CATEGORICAL].astype(object).where(X[CATEGORICAL].notna(), "Unknown")
    X["years"] = pd.to_numeric(X["years"], errors="coerce")
    return X


def build() -> Pipeline:
    years = make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(_years_curve))
    columns = ColumnTransformer([
        ("categories", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=MIN_CATEGORY), CATEGORICAL),
        ("years", years, ["years"]),
    ])
    return make_pipeline(columns, Ridge(alpha=1.0))


def train(df: pd.DataFrame) -> Pipeline:
    return build().fit(features(df), np.log(df.salary))


def predict(model: Pipeline, rows: pd.DataFrame) -> np.ndarray:
    """Predicted annual USD salary. The model works in logs, so this is closer to a median than a mean."""
    return np.exp(model.predict(features(rows)))


def options(df: pd.DataFrame) -> dict:
    """The answers the model has its own coefficient for, most common first."""
    counts = {name: df[name].dropna().value_counts() for name in CATEGORICAL}
    return {name: c[c >= MIN_CATEGORY].index.tolist() for name, c in counts.items()}


def _country_median(train_df: pd.DataFrame, test_df: pd.DataFrame) -> np.ndarray:
    medians = train_df.groupby("country").salary.median()
    return test_df.country.map(medians).fillna(train_df.salary.median()).to_numpy()


def _score(actual: pd.Series, predicted: np.ndarray) -> dict:
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "median_abs_error": float(median_absolute_error(actual, predicted)),
        "median_abs_pct_error": float(np.median(np.abs(predicted - actual) / actual)),
        "r2_log": float(r2_score(np.log(actual), np.log(predicted))),
        "r2": float(r2_score(actual, predicted)),
    }


def evaluate(df: pd.DataFrame, folds: int = 5) -> dict:
    """Hold out TEST_SIZE of the rows, then repeat with k-fold to show how much the numbers move."""
    train_df, test_df = train_test_split(df, test_size=TEST_SIZE, random_state=SEED)
    cv = {"model": [], "baseline": []}
    for fit_idx, val_idx in KFold(folds, shuffle=True, random_state=SEED).split(df):
        fit_df, val_df = df.iloc[fit_idx], df.iloc[val_idx]
        cv["model"].append(mean_absolute_error(val_df.salary, predict(train(fit_df), val_df)))
        cv["baseline"].append(mean_absolute_error(val_df.salary, _country_median(fit_df, val_df)))
    return {
        "rows": int(len(df)), "train_rows": int(len(train_df)), "test_rows": int(len(test_df)),
        "model": _score(test_df.salary, predict(train(train_df), test_df)),
        "baseline_country_median": _score(test_df.salary, _country_median(train_df, test_df)),
        "cv_mae": {name: {"mean": float(np.mean(v)), "std": float(np.std(v))} for name, v in cv.items()},
        "cv_folds": folds,
    }


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else analysis.default_path()
    print(json.dumps({"file": path.name, **evaluate(analysis.load(path))}, indent=2))
