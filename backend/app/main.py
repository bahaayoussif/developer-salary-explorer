"""FastAPI service for the salary explorer."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import analysis, sample

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = Path(os.getenv("SURVEY_CSV", ROOT / "data" / "sample_survey.csv"))

app = FastAPI(title="Developer Salary Explorer")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@lru_cache
def survey():
    if not DATA_PATH.exists():
        sample.make_sample(DATA_PATH)
    return analysis.load(DATA_PATH)


@app.get("/api/filters")
def filters():
    return {**analysis.filters(survey()), "is_sample": DATA_PATH.name == "sample_survey.csv"}


@app.get("/api/report")
def report(country: str | None = None, dev_type: str | None = None, min_n: int = 30):
    """Everything the page needs for one filter selection."""
    df = analysis.apply_filters(survey(), country, dev_type)
    return {
        "summary": analysis.summary(df),
        "by_country": analysis.by_country(analysis.apply_filters(survey(), None, dev_type), min_n),
        "by_language": analysis.by_language(df, min_n),
        "by_experience": analysis.by_experience(df),
    }
