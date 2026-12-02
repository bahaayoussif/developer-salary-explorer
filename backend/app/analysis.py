"""Load a Stack Overflow Developer Survey export and answer salary questions.

Column names follow recent survey years. If your year differs, edit COLUMNS.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

COLUMNS = {
    "country": "Country",
    "dev_type": "DevType",
    "years": "YearsCodePro",
    "salary": "ConvertedCompYearly",
    "languages": "LanguageHaveWorkedWith",
    "remote": "RemoteWork",
}
SALARY_RANGE = (1_000, 1_000_000)  # drop obvious data-entry outliers
EXPERIENCE_BINS = [(0, 2, "0-2"), (3, 5, "3-5"), (6, 10, "6-10"), (11, 20, "11-20"), (21, 99, "21+")]


def load(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path, usecols=lambda c: c in COLUMNS.values(), low_memory=False)
    df = raw.rename(columns={v: k for k, v in COLUMNS.items()})
    df["years"] = pd.to_numeric(
        df["years"].replace({"Less than 1 year": 0.5, "More than 50 years": 51}), errors="coerce")
    df["salary"] = pd.to_numeric(df["salary"], errors="coerce")
    df = df.dropna(subset=["salary", "country"])
    df = df[df.salary.between(*SALARY_RANGE)]
    df["dev_type"] = df["dev_type"].fillna("Unknown").str.split(";").str[0]
    return df.reset_index(drop=True)


def apply_filters(df: pd.DataFrame, country: str | None, dev_type: str | None) -> pd.DataFrame:
    if country:
        df = df[df.country == country]
    if dev_type:
        df = df[df.dev_type == dev_type]
    return df


def filters(df: pd.DataFrame, min_n: int = 30) -> dict:
    countries = df.country.value_counts()
    types = df.dev_type.value_counts()
    return {"countries": sorted(countries[countries >= min_n].index), "dev_types": sorted(types[types >= min_n].index)}


def summary(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"responses": 0, "median_salary": None, "p25": None, "p75": None}
    q = df.salary.quantile([0.25, 0.5, 0.75])
    return {"responses": int(len(df)), "median_salary": float(q[0.5]), "p25": float(q[0.25]), "p75": float(q[0.75])}


def _median_table(grouped, min_n: int, top: int | None) -> list[dict]:
    table = grouped.salary.agg(median="median", responses="count")
    table = table[table.responses >= min_n].sort_values("median", ascending=False)
    if top:
        table = table.head(top)
    return [{"label": str(i), "median_salary": float(r["median"]), "responses": int(r["responses"])} for i, r in table.iterrows()]


def by_country(df: pd.DataFrame, min_n: int = 30, top: int = 15) -> list[dict]:
    return _median_table(df.groupby("country"), min_n, top)


def by_language(df: pd.DataFrame, min_n: int = 30, top: int = 15) -> list[dict]:
    langs = df.dropna(subset=["languages"]).assign(language=lambda d: d.languages.str.split(";")).explode("language")
    return _median_table(langs.groupby("language"), min_n, top)


def by_experience(df: pd.DataFrame) -> list[dict]:
    rows = []
    for lo, hi, label in EXPERIENCE_BINS:
        part = df[df.years.between(lo - 0.5 if lo == 0 else lo, hi)]
        if len(part):
            rows.append({"label": label, "median_salary": float(part.salary.median()), "responses": int(len(part))})
    return rows
