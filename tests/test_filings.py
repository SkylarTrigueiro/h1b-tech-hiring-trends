import pandas as pd
import pytest
from hiring_patterns.config import PROCESSED_DATA_DIR
from hiring_patterns.filings import (
    OUTPUT,
    classify,
    clean_title,
    latest_decision,
    original_role,
    tidy,
)


def role_of(title, soc="15-1252.00"):
    return classify(clean_title(pd.Series([title])), pd.Series([soc], dtype="string"))[0]


@pytest.mark.parametrize(
    ("title", "role"),
    [
        ("Data Scientist, Analytics", "Data Scientist"),
        ("Software Engineer, Machine Learning", "ML / AI"),
        ("AI Research Scientist", "Applied / Research Scientist"),
        ("Sr. Data Engineer", "Data Engineer"),
        ("Software Development Engineer II", "Software Engineer"),
        ("DevOps Engineer", "Newer Software Titles"),
    ],
)
def test_each_title_gets_one_role(title, role):
    assert role_of(title) == role


def test_ambiguous_titles_need_a_computing_occupation():
    assert pd.isna(role_of("Research Scientist", soc="19-1042.00"))
    assert pd.isna(role_of("Emaildata Sciences Clerk", soc="43-0000.00"))


def test_original_role_matches_exact_titles_only():
    roles = original_role(pd.Series(["Sr. Data Scientist", "Data Scientist, Analytics"]))
    assert roles[0] == "Data Scientist"
    assert pd.isna(roles[1])


def test_repeated_case_keeps_latest_decision():
    cases = pd.DataFrame(
        {"case_number": ["A", "A"], "decided": [2, 1], "case_status": ["Withdrawn", "Certified"]}
    )
    assert latest_decision(cases)["case_status"].tolist() == ["Withdrawn"]


def test_tidy_normalizes_values():
    raw = pd.DataFrame(
        {
            "submitted": ["43831"],
            "decided": ["43838"],
            "start_date": ["43900"],
            "case_status": ["CERTIFIED - WITHDRAWN"],
            "state": ["California"],
            "wage_from": ["50 - 60"],
            "wage_to": [None],
            "wage_unit": ["Hour"],
            "workers": ["1"],
        }
    )
    row = tidy(raw.astype("string")).iloc[0]
    assert row["submitted"] == pd.Timestamp("2020-01-01")
    assert (row["case_status"], row["state"]) == ("Certified-withdrawn", "CA")
    assert row["annual_wage"] == 104_000


@pytest.mark.skipif(not OUTPUT.exists(), reason="run hiring_patterns.filings first")
def test_official_data_agrees_with_scraped_data():
    filings = pd.read_parquet(OUTPUT)
    assert filings["case_number"].is_unique
    dates = filings.loc[filings["original_role"] == "Data Scientist", "submitted"]
    official = dates.dt.year.value_counts()
    scraped = pd.read_csv(
        PROCESSED_DATA_DIR / "h1bDataScientistCleaned.csv", parse_dates=["submitDate"]
    )["submitDate"].dt.year.value_counts()
    for year, count in scraped.items():
        assert official[year] == pytest.approx(count, rel=0.05)
