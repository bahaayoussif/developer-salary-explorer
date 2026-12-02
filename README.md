# Developer Salary Explorer

**Portfolio role:** Data Analyst

Median developer pay by country, language and years of experience, filterable by country and role, plus a small salary model with its measured error.

Stack: Python, FastAPI, pandas, scikit-learn, React (Vite).

## Run it

Backend (Python 3.10+):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend (Node 18+), in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dev server forwards `/api` calls to the backend on port 8000.
Interactive API docs are at http://localhost:8000/docs.

Tests:

```bash
cd backend && pytest
```

## Run it with Docker

```bash
docker compose up --build
```

Open http://localhost:8080 (API docs at http://localhost:8000/docs).

Both images build and the stack runs (checked with Docker 29.9 on macOS, Apple silicon). Ports 8000 and
8080 must be free. If the real survey file is in `backend/data/` when you build, it is copied into the
backend image and the app serves real data.

## How it works

- `app/analysis.py`: loading, cleaning (salary, country names, years) and the grouped medians.
- `app/model.py`: the salary model and its evaluation.
- `app/main.py`: `GET /api/filters`, `GET /api/report?country=&dev_type=`, `GET /api/model` (error metrics),
  `GET /api/predict?country=&dev_type=&years=&remote=` (one predicted salary).
- `frontend/src/App.jsx`: the page. `frontend/src/Estimate.jsx`: the salary estimate card.

## Use real data

The project runs immediately on a small bundled sample. To switch to real data, download
`survey_results_public.csv` for the latest **Stack Overflow Developer Survey** from
https://survey.stackoverflow.co and put it in `backend/data/`. The app picks it up on the next start.
The file is about 122 MB and is git-ignored. To use a file somewhere else:

```bash
cd backend
SURVEY_CSV=/path/to/survey_results_public.csv uvicorn app.main:app --reload
```

Column names change between survey years (2026 uses `Role`, `WorkExp` and `WorkSetting` where earlier
years used `DevType`, `YearsCodePro` and `RemoteWork`). `COLUMNS` at the top of `app/analysis.py` lists
the names to try for each field. Only the 2026 file and the bundled sample have been loaded.

## Cleaning

Measured on the 2026 survey (30,903 responses):

| Step | Rows removed | Rows left |
| --- | ---: | ---: |
| No `ConvertedCompYearly` (annual pay in USD) | 17,396 | 13,507 |
| Pay below $1,000 or above $1,000,000 | 532 | 12,975 |
| Country is "Nomadic" | 7 | 12,968 |
| Student, not employed, retired, or employment not stated | 804 | 12,164 |

Country names are trimmed and normalised: long official names are shortened ("United States of America"
to "United States") and duplicate spellings are merged ("Republic of Korea" and "South Korea"). Years of
experience above 50 are capped at 51. The cleaned data covers 134 countries, 44 of them with at least 30
responses. Median pay is $85,096 (middle half: $50,000 to $132,430).

## Salary model

Ridge regression on log salary, using country, role, years of experience, work setting, employment type,
seniority, organisation size and education. Categories with fewer than 20 responses share one bucket.
It is trained when the API first needs it (well under a second), so there is no model file to ship.

```bash
cd backend && python -m app.model      # prints the metrics below as JSON
```

Measured on the 2026 survey, 9,731 training rows and 2,433 held-out rows (80/20 split, seed 0):

| | Model | Baseline: median of the country |
| --- | ---: | ---: |
| Mean absolute error | $36,554 | $41,873 |
| Median absolute error | $21,080 | $26,000 |
| Median absolute percentage error | 28.7% | 33.0% |
| R² on log salary | 0.558 | 0.426 |
| R² on dollars | 0.417 | 0.280 |
| Mean absolute error, 5-fold cross-validation | $36,137 ± $767 | $41,466 ± $826 |

The model beats the baseline by about 13% on mean absolute error. A typical prediction is still off by
about $21,000, so read it as a rough estimate.

## What is real and what is not

- The bundled survey is **invented**. Do not quote any number from it. The numbers in this README come from the real 2026 survey.
- Medians are not adjusted for cost of living, and the survey is self-selected, so it is not a census of developers.
- Groups with fewer than 30 responses are hidden to avoid noisy medians.
- Only 39% of respondents (12,164 of 30,903) gave usable pay, so the results describe the people who chose to answer that question.
- The model explains a bit over half of the variation in log salary. It knows nothing about city, industry, equity or bonuses.
- The estimate on the page uses country, role, years, work setting, seniority and organisation size. Employment type and education are only available through the API.
- Only 70% of the cleaned responses list languages (8,513 of 12,164), so the language chart is empty for small selections: 11 of the 44 listed countries have no language with 30 responses.
