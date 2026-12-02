import pandas as pd
from fastapi.testclient import TestClient

from app import analysis, model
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


def test_load_reads_newer_column_names_and_cleans_salary_and_country(tmp_path):
    path = tmp_path / "s.csv"
    pd.DataFrame({
        "Country": ["United States of America", " Republic of Korea", "South Korea", "Nomadic", "Germany", "Germany", "France"],
        "Role": ["Developer, back-end"] * 7, "WorkExp": [3, 70, 5, 5, 5, 5, 5],
        "ConvertedCompYearly": ["120,000", "$50000", "60000", "70000", "not sure", "31919353", "40000"],
        "Employment": ["Employed", "Employed", "Employed", "Employed", "Employed", "Employed", "Student"],
        "LanguagesHaveWorkedWith": ["Python"] * 7, "WorkSetting": ["Remote"] * 7,
    }).to_csv(path, index=False)
    df = analysis.load(path)
    # dropped: not a country, unparseable salary, salary above the range, a student's income
    assert df.country.tolist() == ["United States", "South Korea", "South Korea"]
    assert df.salary.tolist() == [120_000, 50_000, 60_000]
    assert df.years.tolist() == [3, analysis.MAX_YEARS, 5]
    assert df.dev_type.eq("Developer, back-end").all() and df.remote.eq("Remote").all()


def test_load_names_the_missing_column(tmp_path):
    path = tmp_path / "s.csv"
    pd.DataFrame({"Country": ["A"], "Salary": [1]}).to_csv(path, index=False)
    try:
        analysis.load(path)
    except ValueError as e:
        assert "salary" in str(e)
    else:
        raise AssertionError("expected a ValueError")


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


def test_model_beats_the_country_median_on_the_sample():
    df = analysis.load(analysis.default_path())
    report = model.evaluate(df, folds=3)
    assert report["train_rows"] + report["test_rows"] == report["rows"] == len(df)
    assert report["model"]["mae"] < report["baseline_country_median"]["mae"]
    assert report["cv_mae"]["model"]["mean"] < report["cv_mae"]["baseline"]["mean"]


def test_model_and_predict_endpoints():
    f = client.get("/api/filters").json()
    report = client.get("/api/model").json()
    assert report["model"]["mae"] > 0
    assert f["countries"][0] in report["options"]["country"] and report["options"]["remote"]
    junior = client.get("/api/predict", params={"country": f["countries"][0], "dev_type": f["dev_types"][0], "years": 1}).json()
    senior = client.get("/api/predict", params={"country": f["countries"][0], "dev_type": f["dev_types"][0], "years": 15}).json()
    assert 0 < junior["predicted_salary"] < senior["predicted_salary"]
    assert 0 < junior["typical_error_pct"] < 1
    # a country the model never saw and no other details still gets an answer
    assert client.get("/api/predict", params={"country": "Atlantis"}).json()["predicted_salary"] > 0
