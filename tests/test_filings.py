import pandas as pd
import pytest
from hiring_patterns.extract import match_columns
from hiring_patterns.filings import annual_wage, classify, clean_title, latest_decision, tidy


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


@pytest.mark.parametrize(
    ("title", "role"),
    [
        ("Sr. SW Engineer", "Software Engineer"),
        ("Senior Engineer, Software", "Software Engineer"),
        ("Software Applications Developer", "Software Engineer"),
        ("Applied Sciences", "Applied / Research Scientist"),
        ("Dev Ops Engineer", "Newer Software Titles"),
        ("Member Technical Staff", "Newer Software Titles"),
        ("BigData Engineer", "Data Engineer"),
    ],
)
def test_other_spellings_of_a_title_match(title, role):
    assert role_of(title) == role


@pytest.mark.parametrize(
    "title",
    [
        "Software Development Engineer in Test",
        "Software QA Engineer",
        "Member of Technical Staff, Quality Engineering",
    ],
)
def test_testing_jobs_are_not_software_roles(title):
    assert pd.isna(role_of(title))


@pytest.mark.parametrize(
    ("title", "soc"),
    [
        ("Brazilian Legal Counsel, LLM", "23-1011.00"),
        ("Assistant Professor of Data Science", "25-1021.00"),
        ("AI Sales Engineer", "41-9031.00"),
        ("Data Analyst", None),
    ],
)
def test_roles_need_a_related_occupation(title, soc):
    assert pd.isna(role_of(title, soc=soc))


def test_data_roles_are_kept_in_science_and_business_occupations():
    assert role_of("Data Scientist", soc="19-1029.01") == "Data Scientist"
    assert role_of("Marketing Data Analyst", soc="13-1161.00") == "Data Analyst"


@pytest.mark.parametrize(
    "title", ["Research Scientist", "Production Engineer", "Backend Engineer"]
)
def test_ambiguous_titles_need_a_computing_occupation(title):
    assert pd.isna(role_of(title, soc="19-1042.00"))
    assert not pd.isna(role_of(title))


@pytest.mark.parametrize(
    ("title", "role"),
    [
        ("ETL Developer", "Data Engineer"),
        ("Informatica ETL Developer", "Data Engineer"),
        ("Data Warehouse Specialist", "Data Engineer"),
        ("Sr. Hadoop Developer", "Data Engineer"),
        ("Data Integration Engineer", "Data Engineer"),
        ("Business Intelligence Analyst", "Data Analyst"),
        ("Senior BI Analyst", "Data Analyst"),
        ("Business Intelligence Engineer II", "Data Analyst"),
    ],
)
def test_older_names_for_a_job_count_as_the_job(title, role):
    assert role_of(title) == role


@pytest.mark.parametrize(
    "title",
    [
        "ETL Tester",
        "Business Intelligence Developer",
        "Business Intelligence Manager",
        "Hadoop Administrator",
        "Database Administrator",
        "Oracle Developer",
        "Data Architect",
    ],
)
def test_neighbouring_jobs_are_left_out(title):
    assert pd.isna(role_of(title))


def test_unrelated_titles_are_left_out():
    assert pd.isna(role_of("Accountant"))
    assert pd.isna(role_of("Email Campaign Manager"))  # contains the letters "ai" and "ml"


def test_repeated_case_keeps_latest_decision():
    cases = pd.DataFrame(
        {
            "case_number": ["A", "A"],
            "decided": [2, 1],
            "case_status": ["Certified-withdrawn", "Certified"],
        }
    )
    assert latest_decision(cases)["case_status"].tolist() == ["Certified-withdrawn"]


def test_withdrawal_after_certification_still_counts_as_certified():
    cases = pd.DataFrame(
        {
            "case_number": ["A", "A", "B"],
            "decided": [1, 2, 1],
            "case_status": ["Certified", "Withdrawn", "Withdrawn"],
        }
    )
    latest = latest_decision(cases).set_index("case_number")["case_status"]
    assert latest.to_dict() == {"A": "Certified-withdrawn", "B": "Withdrawn"}


def test_salary_filed_with_the_wrong_unit_is_kept_as_yearly():
    amount = pd.Series([50.0, 83_000.0, 9_000.0, 120_000.0])
    unit = pd.Series(["Hour", "Hour", "Month", "Year"])
    assert annual_wage(amount, unit).tolist() == [104_000, 83_000, 108_000, 120_000]


def test_tidy_normalizes_values():
    raw = pd.DataFrame(
        {
            "submitted": ["43831"],
            "decided": ["43838"],
            "start_date": ["43900"],
            "case_status": ["CERTIFIED - WITHDRAWN"],
            "state": ["California"],
            "city": ["SAN  JOSE, CA"],
            "wage_level": ["Level II"],
            "wage_from": ["50 - 60"],
            "wage_to": [None],
            "wage_unit": ["Hour"],
            "workers": ["1"],
        }
    )
    row = tidy(raw.astype("string")).iloc[0]
    assert row["submitted"] == pd.Timestamp("2020-01-01")
    assert (row["case_status"], row["state"]) == ("Certified-withdrawn", "CA")
    assert (row["city"], row["wage_level"]) == ("San Jose", "II")
    assert row["annual_wage"] == 104_000


def test_missing_source_column_is_an_error():
    with pytest.raises(ValueError, match="case_number"):
        match_columns({"A": "JOB_TITLE"})
