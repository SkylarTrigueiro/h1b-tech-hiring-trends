"""Clean the scraped H-1B filings: data/raw -> data/processed."""

import pandas as pd

from hiring_patterns.config import PROCESSED_DATA_DIR, RAW_DATA_DIR

ROLES = ("Data Analyst", "Data Scientist", "Software Engineer")
FIRST_YEAR = 2015

# Employers that file under many legal names, collapsed to one label.
EMPLOYER_GROUPS = ("amazon", "google", "adobe")

# Scraped title pattern -> standardized seniority. Numbered levels are an assumption:
# level 1 = Associate, level 2 = no prefix, level 3 = Senior.
PREFIXES = {
    "JR. ": "Junior ",
    "JUNIOR ": "Junior ",
    "ASSOCIATE ": "Associate ",
    "": "",
    "SR ": "Senior ",
    "SR. ": "Senior ",
    "SENIOR ": "Senior ",
    "STAFF ": "Staff ",
    "PRINCIPAL ": "Principal ",
    "LEAD ": "Lead ",
}
SUFFIXES = {
    " 1": "Associate ",
    " 2": "",
    " 3": "Senior ",
    " I": "Associate ",
    " II": "",
    " III": "Senior ",
}


def read_raw(role: str) -> pd.DataFrame:
    """Load scraped filings.

    Missing markers are explicit because pandas versions disagree on whether "None" is one.
    """
    path = RAW_DATA_DIR / f"{file_stem(role)}.csv"
    return pd.read_csv(
        path, index_col=0, keep_default_na=False, na_values=["", "nan", "NaN", "NA", "N/A", "NULL"]
    )


def file_stem(role: str) -> str:
    return f"h1b{role.replace(' ', '')}"


def title_map(role: str) -> dict[str, str]:
    """Map every scraped spelling of a role to its standardized title."""
    base = role.upper()
    titles = {prefix + base: level + role for prefix, level in PREFIXES.items()}
    titles |= {base + suffix: level + role for suffix, level in SUFFIXES.items()}
    return titles


def group_employer(name: str) -> str:
    """Lowercase an employer name and collapse known subsidiaries."""
    name = name.lower()
    for group in EMPLOYER_GROUPS:
        if group in name:
            return group
    return name


def clean(raw: pd.DataFrame, role: str) -> pd.DataFrame:
    """Drop filings before FIRST_YEAR and standardize employers and titles."""
    submitted = pd.to_datetime(raw["submitDate"])
    df = raw[submitted.dt.year >= FIRST_YEAR].sort_values("submitDate", kind="stable")
    df = df.reset_index(drop=True)
    text = df.columns.drop("salary")
    df[text] = df[text].astype(object).fillna("missing")
    df["employer"] = df["employer"].map(group_employer)
    df["title"] = df["title"].map(title_map(role))
    return df


def main() -> None:
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    for role in ROLES:
        cleaned = clean(read_raw(role), role)
        cleaned.to_csv(PROCESSED_DATA_DIR / f"{file_stem(role)}Cleaned.csv")
        print(f"{role}: {len(cleaned):,} filings")


if __name__ == "__main__":
    main()
