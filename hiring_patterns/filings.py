"""Build one clean table of LCA filings for the roles studied.

Reads data/external/oflc_parquet and writes data/processed/lca_filings.parquet.
"""

import re
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from hiring_patterns.config import PROCESSED_DATA_DIR
from hiring_patterns.extract import PARQUET_DIR

OUTPUT = PROCESSED_DATA_DIR / "lca_filings.parquet"
FIRST_DATE = "2014-10-01"  # start of fiscal year 2015

# Checked in order; the first match wins, so each filing has exactly one role.
ROLE_PATTERNS = {
    "Data Scientist": r"\bDATA SCIEN",
    "Applied / Research Scientist": r"\b(?:APPLIED|RESEARCH) SCIENTIST",
    "ML / AI": (
        r"\bMACHINE LEARNING\b|\bML\b|\bMLOPS\b|\bDEEP LEARNING\b|\bAI\b|\bARTIFICIAL INTELL"
        r"|\bGENAI\b|\bGENERATIVE AI\b|\bLLM\b|\bNLP\b|\bNATURAL LANGUAGE\b|\bCOMPUTER VISION\b"
    ),
    "Data Engineer": r"\bDATA ENG|\bANALYTICS ENG",
    "Data Analyst": r"\bDATA ANALYST",
    "Software Engineer": r"\bSOFTWARE (?:DEV|ENG)|\bSDE\b|\bSWE\b",
    "Newer Software Titles": (
        r"\bMEMBER OF TECH|\bFULL ?STACK|\bDEVOPS\b|\bSITE RELIAB|\bSRE\b|\bPLATFORM ENG"
        r"|\bBACK ?END (?:DEV|ENG)|\bFRONT ?END (?:DEV|ENG)|\bCLOUD ENG|\bPRODUCTION ENG"
    ),
}
# Titles also common outside computing (biology, manufacturing): require SOC group 15.
AMBIGUOUS = r"\b(?:APPLIED|RESEARCH) SCIENTIST|\bMEMBER OF TECH|\bPRODUCTION ENG"

# Columns published in the final table. Case numbers are dropped after removing repeats: they
# identify single filings, are not used in the analysis and make up much of the file size.
KEEP = [
    "submitted",
    "fiscal_year",
    "case_status",
    "role",
    "job_title",
    "soc_code",
    "employer",
    "city",
    "state",
    "full_time",
    "new_employment",
    "annual_wage",
    "wage_level",
]

PER_YEAR = {"Year": 1, "Month": 12, "Bi-Weekly": 26, "Week": 52, "Hour": 2080}

STATES = {
    name.upper(): code
    for code, name in (
        pair.split(":")
        for pair in [
            "AL:Alabama",
            "AK:Alaska",
            "AZ:Arizona",
            "AR:Arkansas",
            "CA:California",
            "CO:Colorado",
            "CT:Connecticut",
            "DE:Delaware",
            "DC:District of Columbia",
            "FL:Florida",
            "GA:Georgia",
            "HI:Hawaii",
            "ID:Idaho",
            "IL:Illinois",
            "IN:Indiana",
            "IA:Iowa",
            "KS:Kansas",
            "KY:Kentucky",
            "LA:Louisiana",
            "ME:Maine",
            "MD:Maryland",
            "MA:Massachusetts",
            "MI:Michigan",
            "MN:Minnesota",
            "MS:Mississippi",
            "MO:Missouri",
            "MT:Montana",
            "NE:Nebraska",
            "NV:Nevada",
            "NH:New Hampshire",
            "NJ:New Jersey",
            "NM:New Mexico",
            "NY:New York",
            "NC:North Carolina",
            "ND:North Dakota",
            "OH:Ohio",
            "OK:Oklahoma",
            "OR:Oregon",
            "PA:Pennsylvania",
            "RI:Rhode Island",
            "SC:South Carolina",
            "SD:South Dakota",
            "TN:Tennessee",
            "TX:Texas",
            "UT:Utah",
            "VT:Vermont",
            "VA:Virginia",
            "WA:Washington",
            "WV:West Virginia",
            "WI:Wisconsin",
            "WY:Wyoming",
            "PR:Puerto Rico",
            "GU:Guam",
            "VI:Virgin Islands",
            "MP:Northern Mariana Islands",
            "AS:American Samoa",
        ]
    )
}


def excel_date(serial: pd.Series) -> pd.Series:
    days = pd.to_numeric(serial, errors="coerce")
    return pd.to_datetime(days, unit="D", origin="1899-12-30").dt.normalize()


def clean_title(title: pd.Series) -> pd.Series:
    title = title.fillna("").str.upper().str.replace(r"[^A-Z0-9]+", " ", regex=True)
    return title.str.strip()


def classify(title: pd.Series, soc_code: pd.Series) -> pd.Series:
    """Assign one role per filing from its cleaned title; unmatched titles are <NA>."""
    role = pd.Series(pd.NA, index=title.index, dtype="string")
    for name, pattern in ROLE_PATTERNS.items():
        role = role.mask(role.isna() & title.str.contains(pattern, regex=True), name)
    computing = soc_code.str.strip().str.startswith("15").fillna(False).astype(bool)
    drop = title.str.contains(AMBIGUOUS, regex=True) & ~computing
    return role.mask(drop & role.isin(["Applied / Research Scientist", "Newer Software Titles"]))


def latest_decision(cases: pd.DataFrame) -> pd.DataFrame:
    """Keep each case once. Some quarterly files are cumulative, and a certified case can
    reappear as withdrawn."""
    cases = cases.sort_values(["decided", "case_number"], kind="stable")
    return cases.drop_duplicates("case_number", keep="last")


def load(path) -> pd.DataFrame:
    df = pd.read_parquet(path)
    df["role"] = classify(clean_title(df["job_title"]), df["soc_code"])
    return df[df["role"].notna()]


def tidy(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for column in ("submitted", "decided", "start_date"):
        df[column] = excel_date(df[column])
    df["case_status"] = (
        df["case_status"].str.upper().str.replace(r"\s*-\s*", "-", regex=True).str.capitalize()
    )
    state = df["state"].str.upper().str.strip()
    df["state"] = state.map(STATES).fillna(state).astype("string")
    wage = df["wage_from"].str.extract(r"([\d.]+)", expand=False)  # FY2015: "66000 - 70000"
    df["annual_wage"] = pd.to_numeric(wage, errors="coerce") * df["wage_unit"].map(PER_YEAR)
    counts = [c for c in df if re.search("employment|employer$|petition|workers", c)]
    for column in set(counts) - {"employer"}:
        df[column] = pd.to_numeric(df[column], errors="coerce").astype("Int32")
    return df.drop(columns=["wage_from", "wage_to", "wage_unit"])


def build() -> pd.DataFrame:
    with ThreadPoolExecutor(max_workers=8) as pool:
        parts = list(pool.map(load, sorted(PARQUET_DIR.glob("*.parquet"))))
    df = latest_decision(tidy(pd.concat(parts, ignore_index=True)))
    df = df[df["submitted"] >= FIRST_DATE]
    df["fiscal_year"] = df["submitted"].dt.year + (df["submitted"].dt.month >= 10)
    df = df.sort_values(["submitted", "case_number"]).reset_index(drop=True)
    return df[KEEP]


def main() -> None:
    df = build()
    df.to_parquet(OUTPUT, index=False, compression="zstd")
    print(f"{len(df):,} filings, {OUTPUT.stat().st_size / 1e6:.0f} MB")
    print(df["role"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
