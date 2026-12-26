"""Summary tables behind each chart. Every function returns a small DataFrame."""

import pandas as pd

from hiring_patterns.config import RAW_DATA_DIR
from hiring_patterns.filings import OUTPUT

# Withdrawn-after-certification filings count: recent years have had less time to withdraw.
CERTIFIED = ("Certified", "Certified-withdrawn")
DATA_ROLES = [
    "Data Engineer",
    "Data Scientist",
    "ML / AI",
    "Data Analyst",
    "Applied / Research Scientist",
]
PLAUSIBLE_WAGE = (30_000, 1_000_000)  # outside this, the pay unit is usually misreported

# Employers file through many legal entities; these are the largest ones worth combining.
EMPLOYERS = {
    "Amazon": r"\bAMAZON",
    "Meta": r"\bMETA PLATFORMS|\bFACEBOOK",
    "Google": r"\bGOOGLE\b",
    "Apple": r"^APPLE INC",
    "Microsoft": r"^MICROSOFT",
    "Walmart": r"^WAL ?MART",
    "Capital One": r"^CAPITAL ONE",
    "TikTok / ByteDance": r"\bTIKTOK\b|\bBYTEDANCE\b|^TT COMMERCE",
    "CVS Health": r"^CVS|^CAREMARK|^AETNA",
    "Deloitte": r"^DELOITTE",
    "JPMorgan Chase": r"^JP ?MORGAN",
    "LinkedIn": r"^LINKEDIN",
    "Adobe": r"^ADOBE",
    "Tesla": r"^TESLA",
    "Fidelity": r"^FIDELITY TECHNOLOGY",
    "PayPal": r"^PAYPAL",
    "Nvidia": r"^NVIDIA",
    "Accenture": r"^ACCENTURE",
}


def load() -> pd.DataFrame:
    """Certified filings only."""
    filings = pd.read_parquet(OUTPUT)
    return filings[filings["case_status"].isin(CERTIFIED)]


def data_roles(filings: pd.DataFrame) -> pd.DataFrame:
    return filings[filings["role"].isin(DATA_ROLES)]


def filings_by_role(filings: pd.DataFrame) -> pd.DataFrame:
    return pd.crosstab(filings["fiscal_year"], filings["role"])


def ai_titles(filings: pd.DataFrame) -> pd.Series:
    """Filings per year in the ML / AI group whose title names AI rather than only ML."""
    pattern = r"\bAI\b|\bARTIFICIAL INTELL|\bGENAI\b|\bGENERATIVE AI\b|\bLLM\b"
    group = filings[filings["role"] == "ML / AI"]
    named = group["job_title"].str.upper().str.contains(pattern, regex=True)
    return group[named].groupby("fiscal_year").size()


def price_index() -> pd.Series:
    """Average CPI-U per fiscal year, as a multiplier into the latest year's dollars."""
    cpi = pd.read_csv(RAW_DATA_DIR / "cpi_u.csv", parse_dates=["month"])
    fiscal_year = cpi["month"].dt.year + (cpi["month"].dt.month >= 10)
    average = cpi["cpi_u"].groupby(fiscal_year).mean().loc[2015:2026]
    return average.iloc[-1] / average


def median_wages(filings: pd.DataFrame, real: bool = True) -> pd.DataFrame:
    """Median offered annual wage by role, excluding part-time jobs."""
    usable = filings[
        filings["annual_wage"].between(*PLAUSIBLE_WAGE) & filings["full_time"].ne("N").fillna(True)
    ]
    wages = usable.groupby(["fiscal_year", "role"])["annual_wage"].median().unstack()
    return wages.mul(price_index(), axis=0) if real else wages


def state_shares(filings: pd.DataFrame) -> pd.DataFrame:
    """Percent of each year's filings by worksite state."""
    return pd.crosstab(filings["fiscal_year"], filings["state"], normalize="index") * 100


def group_employers(names: pd.Series) -> pd.Series:
    cleaned = names.str.upper().str.replace(r"[^A-Z0-9& ]", "", regex=True).str.strip()
    grouped = cleaned.str.title()
    for label, pattern in EMPLOYERS.items():
        grouped = grouped.mask(cleaned.str.contains(pattern, regex=True), label)
    return grouped


def top_employers(filings: pd.DataFrame, year: int, count: int = 12) -> pd.Series:
    employers = group_employers(filings.loc[filings["fiscal_year"] == year, "employer"])
    return employers.value_counts().head(count)


def first_quarter_share(filings: pd.DataFrame) -> pd.DataFrame:
    """Of filings made January-June, the percent made by March, for new and other hires.

    Starts in 2017, the first calendar year that records whether a filing is for a new hire.
    """
    first_half = filings[filings["submitted"].dt.month <= 6]
    year = first_half["submitted"].dt.year.rename("year")
    hire = first_half["new_employment"].gt(0).map({True: "New hires", False: "All others"})
    in_q1 = first_half["submitted"].dt.month <= 3
    return in_q1.groupby([year, hire.rename("hire")]).mean().unstack().loc[2017:] * 100
