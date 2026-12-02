import pandas as pd
from fastapi.testclient import TestClient

from app import analysis
from app.main import app

client = TestClient(app)


def test_load_cleans_years_and_outliers(tmp_path):
    path = tmp_path / "s.csv"
    pd.DataFrame({
        "Country": ["A", "A", "B", None], "DevType": ["x;y", None, "x", "x"],
        "YearsCodePro": ["Less than 1 year", "5", "More than 50 years", "3"],
        "ConvertedCompYearly": [50_000, 5, 80_000, 60_000], "LanguageHaveWorkedWith": ["Python;SQL", "Go", "Python", "Go"],
    }).to_csv(path, index=False)
    df = analysis.load(path)
    assert len(df) == 2  # the 5-dollar outlier and the row without a country are dropped
    assert df.years.tolist() == [0.5, 51]
    assert df.dev_type.tolist() == ["x", "x"]


def test_by_language_explodes():
    df = pd.DataFrame({"salary": [100.0, 200.0, 300.0], "languages": ["Python;SQL", "Python", "SQL"]})
    rows = {r["label"]: r for r in analysis.by_language(df, min_n=1)}
    assert rows["Python"]["median_salary"] == 150 and rows["SQL"]["median_salary"] == 200


def test_report_endpoint_and_filtering():
    f = client.get("/api/filters").json()
    assert f["countries"] and f["dev_types"]
    everything = client.get("/api/report").json()
    one = client.get("/api/report", params={"country": f["countries"][0]}).json()
    assert 0 < one["summary"]["responses"] < everything["summary"]["responses"]
    assert everything["by_experience"][0]["label"] == "0-2"
