import pandas as pd
import pytest
from hiring_patterns.companies import COMPANIES, PARENTS, add_companies, clean_name, company_name


@pytest.mark.parametrize(
    "name",
    [
        "Acme Data, Inc.",
        "ACME DATA INC",
        "The Acme Data Company, LLC",
        "Acme Data LLC d/b/a Zed",
        "Acme Data, Inc. (a Zed Holdings company)",
        "Acme Data Inc DUNS 123456789",
    ],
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


def test_curly_apostrophe_is_dropped_like_a_straight_one():
    assert clean_name("Kohl’s, Inc.") == clean_name("Kohl's, Inc.") == "KOHLS"


@pytest.mark.parametrize(
    ("name", "company"),
    [
        ("Federal Express Corporation", "FedEx"),
        ("FedEx Dataworks, Inc.", "FedEx"),
        ("Fidelity Brokerage Services LLC", "Fidelity"),
        ("TikTok U.S. Data Security Inc.", "TikTok US joint venture"),
    ],
)
def test_legal_entities_of_one_company(name, company):
    assert company_name(name) == company


@pytest.mark.parametrize(
    "name",
    [
        "Intuitive Surgical, Inc.",
        "Blockchain Technologies",
        "OptumSoft, Inc.",
        "Hinge Health",
        "Capital Group Companies Global",
        "HCL Global Systems Inc",
        "Intelliswift Software",
    ],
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


@pytest.mark.parametrize(
    ("name", "company", "parent"),
    [
        ("Fidelity National Information Services, Inc.", "FIS", "FIS"),
        ("Total System Services LLC", "TSYS", "FIS"),
        ("Worldpay, LLC", "Worldpay", "Global Payments"),
        ("X.AI LLC", "xAI", "SpaceX"),
        ("Twitter, Inc.", "X (Twitter)", "SpaceX"),
        ("Brex Inc.", "Brex", "Capital One"),
        ("DFS Services LLC", "Discover", "Capital One"),
        ("84.51 LLC", "84.51", "Kroger"),
        ("Bill Me Later, Inc.", "Bill Me Later", "PayPal"),
        ("Rock Central LLC", "Rocket Companies", "Rocket Companies"),
        ("Genentech, Inc.", "Genentech", "Roche"),
        ("The Climate Corporation", "Climate Corporation", "Bayer"),
        ("Juniper Networks, Inc.", "Juniper Networks", "Hewlett Packard Enterprise"),
        ("AppNexus Inc.", "Xandr", "Microsoft"),
        ("Apple Payments Services LLC", "Apple", "Apple"),
    ],
)
def test_companies_found_by_research(name, company, parent):
    row = add_companies(pd.DataFrame({"employer": [name]})).iloc[0]
    assert (row["company"], row["parent"]) == (company, parent)


@pytest.mark.parametrize(
    ("name", "company"),
    [
        ("Verily Life Sciences LLC", "Verily"),  # Alphabet lost control in March 2026
        ("TikTok USDS Joint Venture LLC", "TikTok US joint venture"),  # ByteDance holds 19.9%
        ("Siemens Energy, Inc.", "Siemens Energy"),  # separate from Siemens since 2020
        ("WarnerMedia Services, LLC", "Warner Bros. Discovery"),  # Paramount's after FY2026
    ],
)
def test_companies_without_a_controlling_parent(name, company):
    row = add_companies(pd.DataFrame({"employer": [name]})).iloc[0]
    assert (row["company"], row["parent"]) == (company, company)


@pytest.mark.parametrize(
    "name",
    [
        "Rocket Software, Inc.",
        "Rocket Lawyer Incorporated",
        "Quicken Inc.",
        "EMC Consulting Group Inc",
        "Paramount Software Solutions, Inc",
        "Marvel Technologies Inc",
        "Braintree Consultants LLC",
        "GM Infotech Inc",
        "Meta IT Systems LLC",
        "Altair Technologies Inc",
        "Spectrum Logix LLC",
    ],
)
def test_unrelated_firms_with_a_famous_word_stay_separate(name):
    assert company_name(name) not in COMPANIES
