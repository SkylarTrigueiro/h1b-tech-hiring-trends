import pandas as pd
import pytest
from hiring_patterns.extract import match_columns
from hiring_patterns.filings import classify, clean_title, latest_decision, tidy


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


@pytest.mark.parametrize("title", ["Research Scientist", "Production Engineer"])
def test_ambiguous_titles_need_a_computing_occupation(title):
    assert pd.isna(role_of(title, soc="19-1042.00"))
    assert not pd.isna(role_of(title))


def test_unrelated_titles_are_left_out():
    assert pd.isna(role_of("Accountant"))
    assert pd.isna(role_of("Email Campaign Manager"))  # contains the letters "ai" and "ml"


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


def test_missing_source_column_is_an_error():
    with pytest.raises(ValueError, match="case_number"):
        match_columns({"A": "JOB_TITLE"})
