import pandas as pd

from agri_platform.agents.etl import transform_data
from agri_platform.agents.validation import validate_data
from agri_platform.reporting import build_uploaded_eda_pdf


def test_uploaded_eda_report_contains_full_dataset_analysis():
    raw = pd.DataFrame({
        "rainfall": [10.0, None, 30.0],
        "crop": ["rice", "wheat", "rice"],
    })
    cleaned, actions = transform_data(raw)

    report = build_uploaded_eda_pdf(
        raw,
        cleaned,
        validate_data(cleaned),
        actions,
        "sample.csv",
    )

    assert report.startswith(b"%PDF")
    assert len(report) > 1000
