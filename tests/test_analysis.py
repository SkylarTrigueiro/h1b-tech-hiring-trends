import pandas as pd
import pytest
from hiring_patterns import analysis


@pytest.fixture(scope="module")
def filings():
    return analysis.load()


def test_every_year_is_present_and_certified(filings):
    assert sorted(filings["fiscal_year"].unique()) == list(range(2015, 2027))
    assert set(filings["case_status"]) == set(analysis.CERTIFIED)


def test_latest_year_is_the_price_base():
    index = analysis.price_index()
    assert index.loc[2026] == 1
    assert index.is_monotonic_decreasing


def test_state_shares_sum_to_100(filings):
    totals = analysis.state_shares(filings).sum(axis=1)
    assert totals.tolist() == pytest.approx([100] * 12)


def test_parent_totals_split_main_and_owned_companies():
    rows = pd.DataFrame(
        {
            "fiscal_year": [2026] * 4,
            "employer": ["Microsoft Corp", "LinkedIn Corporation", "GITHUB, INC.", "Acme LLC"],
        }
    )
    table = analysis.top_parents(rows, 2026)
    assert table.loc["Microsoft"].to_dict() == {"Main company": 1, "Owned companies": 2}
    assert table.loc["Acme"].to_dict() == {"Main company": 1, "Owned companies": 0}


def test_first_quarter_share_uses_filing_month():
    rows = pd.DataFrame(
        {
            "submitted": pd.to_datetime(["2017-03-31", "2017-04-01", "2017-07-01", "2017-05-01"]),
            "new_employment": pd.array([1, 1, 1, 0], dtype="Int32"),
        }
    )
    shares = analysis.first_quarter_share(rows)
    assert shares.loc[2017].to_dict() == {"New hires": 50, "All others": 0}
