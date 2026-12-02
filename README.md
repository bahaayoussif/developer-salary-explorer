# Developer Salary Explorer

**Portfolio role:** Data Analyst

Median developer pay by country, language and years of experience, filterable by country and role.

Stack: Python, FastAPI, React (Vite).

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

Open http://localhost:8080 (API docs at http://localhost:8000/docs). The
Docker files were written carefully but could not be built in the environment
that produced this project, so treat the first build as a test.

## How it works

- `app/analysis.py`: cleaning (outliers, text year values) and the grouped medians.
- `app/main.py`: `GET /api/filters`, `GET /api/report?country=&dev_type=`.

## Use real data

The project runs immediately on a small bundled sample. To switch to real data:

Download the latest **Stack Overflow Developer Survey** results (`survey_results_public.csv`).

```bash
cd backend
SURVEY_CSV=/path/to/survey_results_public.csv uvicorn app.main:app --reload
```

Column names change slightly between survey years. If loading fails, edit `COLUMNS` at the top of `app/analysis.py`.

## What is real and what is not

- The bundled survey is **invented**. Do not quote any number from it.
- Medians are not adjusted for cost of living, and the survey is self-selected, so it is not a census of developers.
- Groups with fewer than 30 responses are hidden to avoid noisy medians.
