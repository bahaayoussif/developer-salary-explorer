import os
from pathlib import Path

# Tests always run on the bundled sample, even when the real survey is sitting in data/.
os.environ["SURVEY_CSV"] = str(Path(__file__).resolve().parents[1] / "data" / "sample_survey.csv")
