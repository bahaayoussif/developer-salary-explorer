"""FastAPI service for the salary explorer."""
from __future__ import annotations

from functools import lru_cache

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import analysis, model, sample

DATA_PATH = analysis.default_path()

app = FastAPI(title="Developer Salary Explorer")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@lru_cache
def survey():
    if not DATA_PATH.exists():
        sample.make_sample(DATA_PATH)
    return analysis.load(DATA_PATH)


@lru_cache
def salary_model():
    return model.train(survey())


@lru_cache
def model_metrics():
    return model.evaluate(survey())


@app.get("/api/filters")
def filters():
    return {**analysis.filters(survey()), "is_sample": DATA_PATH.name == analysis.SAMPLE_CSV}


@app.get("/api/model")
def model_report():
    """Held-out error of the salary model next to a country-median baseline."""
    return {**model_metrics(), "options": model.options(survey()), "is_sample": DATA_PATH.name == analysis.SAMPLE_CSV}


@app.get("/api/predict")
def predict(country: str, dev_type: str | None = None, years: float | None = None, remote: str | None = None,
            employment: str | None = None, seniority: str | None = None, org_size: str | None = None,
            education: str | None = None):
    """Predicted annual USD salary for one profile. Anything left out is treated as unknown."""
    row = pd.DataFrame([{"country": country, "dev_type": dev_type, "years": years, "remote": remote,
                         "employment": employment, "seniority": seniority, "org_size": org_size, "education": education}])
    return {"predicted_salary": float(model.predict(salary_model(), row)[0]),
            "typical_error": model_metrics()["model"]["median_abs_error"],
            "typical_error_pct": model_metrics()["model"]["median_abs_pct_error"]}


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
