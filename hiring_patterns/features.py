"""Aggregate cleaned filings into the series used by the analysis."""

import pandas as pd


def filings_by_quarter(filings: pd.DataFrame) -> pd.Series:
    """Count filings per calendar quarter of submission, e.g. index '2020-Q1'."""
    quarter = pd.to_datetime(filings["submitDate"]).dt.to_period("Q")
    counts = quarter.value_counts().sort_index()
    counts.index = counts.index.strftime("%Y-Q%q")
    return counts.rename("filings")
