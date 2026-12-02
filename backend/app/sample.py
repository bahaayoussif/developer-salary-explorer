"""Synthetic survey rows using the real survey's column names.

The numbers are invented. They exist only so the app runs before you download
the real survey, and must not be quoted as findings.
"""
from pathlib import Path

import numpy as np
import pandas as pd

COUNTRIES = [f"Sample Country {i}" for i in range(1, 9)]
DEV_TYPES = ["Developer, back-end", "Developer, full-stack", "Developer, front-end", "Data scientist or machine learning specialist", "DevOps specialist"]
LANGUAGES = ["Python", "JavaScript", "TypeScript", "SQL", "Java", "C#", "Go", "Rust", "C++", "Kotlin"]


def make_sample(path: Path, rows: int = 3000, seed: int = 0) -> None:
    rng = np.random.default_rng(seed)
    country_factor = dict(zip(COUNTRIES, rng.uniform(0.4, 1.6, len(COUNTRIES))))
    type_factor = dict(zip(DEV_TYPES, rng.uniform(0.85, 1.25, len(DEV_TYPES))))
    lang_bonus = dict(zip(LANGUAGES, rng.uniform(-0.08, 0.12, len(LANGUAGES))))
    records = []
    for _ in range(rows):
        country, dev = rng.choice(COUNTRIES), rng.choice(DEV_TYPES)
        years = float(np.clip(rng.gamma(2.2, 3.5), 0, 40))
        langs = list(rng.choice(LANGUAGES, size=int(rng.integers(1, 5)), replace=False))
        salary = 45_000 * country_factor[country] * type_factor[dev] * (1 + 0.045 * min(years, 20))
        salary *= (1 + sum(lang_bonus[l] for l in langs)) * rng.lognormal(0, 0.25)
        records.append({
            "Country": country, "DevType": dev,
            "YearsCodePro": "Less than 1 year" if years < 1 else str(int(round(years))),
            "ConvertedCompYearly": round(salary), "LanguageHaveWorkedWith": ";".join(langs),
            "RemoteWork": rng.choice(["Remote", "Hybrid (some remote, some in-person)", "In-person"]),
        })
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records).to_csv(path, index=False)
