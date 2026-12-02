"""Load a Stack Overflow Developer Survey export and answer salary questions.

Column names changed between survey years; COLUMNS lists the names to try for each field.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
REAL_CSV, SAMPLE_CSV = "survey_results_public.csv", "sample_survey.csv"

# Our name -> the survey's name, newest survey year first. The first one found in the file wins.
COLUMNS = {
    "country": ["Country"],
    "dev_type": ["Role", "DevType"],
    "years": ["WorkExp", "YearsCodePro"],
    "salary": ["ConvertedCompYearly"],
    "languages": ["LanguagesHaveWorkedWith", "LanguageHaveWorkedWith"],
    "remote": ["WorkSetting", "RemoteWork"],
    "employment": ["Employment"],
    "seniority": ["ICorPM"],
    "org_size": ["OrgSize"],
    "education": ["Education", "EdLevel"],
}
REQUIRED = ("country", "salary")
SALARY_RANGE = (1_000, 1_000_000)  # drop obvious data-entry outliers
MAX_YEARS = 51  # "More than 50 years"; larger numeric answers are capped here
NOT_WORKING = {"Student", "Not employed", "Retired", "I prefer not to say"}  # their "salary" is not a developer wage
NOT_A_COUNTRY = {"Nomadic"}
# The survey lists a few countries under two spellings and truncates some long names.
COUNTRY_NAMES = {
    "United States of America": "United States",
    "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
    "Russian Federation": "Russia",
    "Republic of Korea": "South Korea",
    "Democratic People's Republic of Korea": "North Korea",
    "Republic of Moldova": "Moldova",
    "Republic of North Macedonia": "North Macedonia",
    "Hong Kong (S.A.R.)": "Hong Kong",
    "Iran, Islamic Republic of...": "Iran",
    "Venezuela, Bolivarian Republic of...": "Venezuela",
    "Congo, Republic of the...": "Republic of the Congo",
    "Viet Nam": "Vietnam",
    "Syrian Arab Republic": "Syria",
    "Libyan Arab Jamahiriya": "Libya",
    "United Republic of Tanzania": "Tanzania",
    "Lao People's Democratic Republic": "Laos",
    "Brunei Darussalam": "Brunei",
}
EXPERIENCE_BINS = [(0, 2, "0-2"), (3, 5, "3-5"), (6, 10, "6-10"), (11, 20, "11-20"), (21, 99, "21+")]


def default_path() -> Path:
    """SURVEY_CSV if set, else the real survey when it has been dropped into data/, else the bundled sample."""
    if os.getenv("SURVEY_CSV"):
        return Path(os.environ["SURVEY_CSV"])
    real = DATA_DIR / REAL_CSV
    return real if real.exists() else DATA_DIR / SAMPLE_CSV


def clean_country(country: pd.Series) -> pd.Series:
    country = country.astype("string").str.strip().replace(COUNTRY_NAMES)
    return country.mask(country.isin(NOT_A_COUNTRY) | (country == "")).astype(object)


def clean_salary(salary: pd.Series) -> pd.Series:
    """Annual USD pay as a number; anything unparseable or outside SALARY_RANGE becomes missing."""
    if not pd.api.types.is_numeric_dtype(salary):
        salary = salary.astype("string").str.replace(r"[,$\s]", "", regex=True)
    salary = pd.to_numeric(salary, errors="coerce")
    return salary.where(salary.between(*SALARY_RANGE))


def load(path: Path) -> pd.DataFrame:
    header = pd.read_csv(path, nrows=0, encoding="utf-8-sig").columns
    found = {name: next((c for c in options if c in header), None) for name, options in COLUMNS.items()}
    missing = [name for name in REQUIRED if not found[name]]
    if missing:
        raise ValueError(f"{path.name} has no column for {missing}; edit COLUMNS in app/analysis.py")
    raw = pd.read_csv(path, usecols=[c for c in found.values() if c], low_memory=False, encoding="utf-8-sig")
    df = raw.rename(columns={c: name for name, c in found.items() if c}).reindex(columns=list(COLUMNS))
    df["years"] = pd.to_numeric(
        df["years"].replace({"Less than 1 year": 0.5, "More than 50 years": MAX_YEARS}), errors="coerce").clip(upper=MAX_YEARS)
    df["salary"] = clean_salary(df["salary"])
    df["country"] = clean_country(df["country"])
    df = df.dropna(subset=["salary", "country"])
    df = df[~df.employment.isin(NOT_WORKING)]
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
