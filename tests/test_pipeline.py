import pandas as pd
import pytest
from hiring_patterns.config import INTERIM_DATA_DIR, PROCESSED_DATA_DIR
from hiring_patterns.dataset import ROLES, clean, file_stem, group_employer, read_raw, title_map
from hiring_patterns.features import filings_by_quarter


def test_title_map_standardizes_levels():
    titles = title_map("Data Scientist")
    assert titles["SR. DATA SCIENTIST"] == "Senior Data Scientist"
    assert titles["DATA SCIENTIST II"] == "Data Scientist"


def test_group_employer_collapses_subsidiaries():
    assert group_employer("AMAZON WEB SERVICES INC") == "amazon"
    assert group_employer("IBM CORPORATION") == "ibm corporation"


@pytest.mark.parametrize("role", ROLES)
def test_clean_reproduces_committed_data(role):
    actual = clean(read_raw(role), role)
    expected = pd.read_csv(PROCESSED_DATA_DIR / f"{file_stem(role)}Cleaned.csv", index_col=0)

    def rows(df):  # order within a day is arbitrary
        df = df.astype(object).where(df.notna(), "").astype(str)
        return df.sort_values(list(df.columns)).reset_index(drop=True)

    pd.testing.assert_frame_equal(rows(actual), rows(expected))


def test_quarterly_counts_match_forecast_input():
    filings = pd.read_csv(PROCESSED_DATA_DIR / "h1bDataScientistCleaned.csv", index_col=0)
    expected = pd.read_excel(INTERIM_DATA_DIR / "jobGrowthByQuarter.xlsx")
    actual = filings_by_quarter(filings)
    assert list(actual.index) == list(expected["Year & Quarter"])
    assert list(actual) == list(expected["Jobs Filled"])
