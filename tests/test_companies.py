import pandas as pd
import pytest
from hiring_patterns.companies import COMPANIES, PARENTS, add_companies, clean_name, company_name


@pytest.mark.parametrize(
    "name",
    ["Acme Data, Inc.", "ACME DATA INC", "The Acme Data Company, LLC", "Acme Data LLC d/b/a Zed"],
)
def test_spellings_of_one_company_match(name):
    assert clean_name(name) == "ACME DATA"


@pytest.mark.parametrize(
    ("name", "company"),
    [
        ("Facebook, Inc.", "Meta"),
        ("INTERNATIONAL BUSINESS MACHINES CORPORATION", "IBM"),
        ("Capital One, National Association", "Capital One"),
        ("JPMorgan Chase &amp; Co.", "JPMorgan Chase"),
        ("Wal-Mart Associates, Inc.", "Walmart"),
        ("X Corp.", "X (Twitter)"),
    ],
)
def test_known_companies(name, company):
    assert company_name(name) == company


@pytest.mark.parametrize(
    "name",
    ["Intuitive Surgical, Inc.", "Blockchain Technologies", "OptumSoft, Inc.", "Hinge Health"],
)
def test_similar_names_stay_separate(name):
    assert company_name(name) not in COMPANIES


def test_company_and_parent_are_both_kept():
    rows = add_companies(pd.DataFrame({"employer": ["Waymo LLC", "Google LLC"]}))
    assert rows["company"].tolist() == ["Waymo", "Google"]
    assert rows["parent"].tolist() == ["Alphabet", "Alphabet"]


def test_every_owned_company_has_a_pattern_and_one_parent():
    owned = [company for companies in PARENTS.values() for company in companies]
    assert set(owned) <= set(COMPANIES)
    assert len(owned) == len(set(owned))
