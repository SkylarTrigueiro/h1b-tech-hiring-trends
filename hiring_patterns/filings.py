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

# Checked in order; the first match wins, so each filing has exactly one role. The evidence
# behind each rule is in notebooks/1.1-st-cleaning-rules.ipynb.
ROLE_PATTERNS = {
    "Data Scientist": r"\bDATA ?SCIEN",
    # "Applied Sciences" and "Research Sciences" are Microsoft's titles since FY2022.
    "Applied / Research Scientist": r"\b(?:APPLIED|RESEARCH) SCIEN(?:TIST|CE)",
    "ML / AI": (
        r"\bMACHINE LEARNING\b|\bML\b|\bMLOPS\b|\bDEEP LEARNING\b|\bAI\b|\bARTIFICIAL INTELL"
        r"|\bGENAI\b|\bGENERATIVE AI\b|\bLLM\b|\bNLP\b|\bNATURAL LANGUAGE\b|\bCOMPUTER VISION\b"
    ),
    # Data engineering is counted as a job, not one title: ETL, data warehouse and big data
    # developers did this work before "data engineer" became the usual name for it.
    "Data Engineer": (
        r"\b(?:BIG)?DATA ?ENG|\bANALYTICS ENG|\bETL\b|\bDATA DEVELOPER"
        r"|\bDATA ?WAREHOUS\w* (?:\w+ )?(?:DEVELOPER|ENGINEER|SPECIALIST)"
        r"|\b(?:BIG ?DATA|HADOOP|SPARK|INFORMATICA|DATA ?STAGE|TALEND|AB ?INITIO|SSIS)"
        r" (?:\w+ )?(?:DEVELOPER|ENGINEER)"
        r"|\bDATA (?:INTEGRATION|PIPELINE|PLATFORM|INFRASTRUCTURE) (?:\w+ )?(?:DEVELOPER|ENGINEER)"
    ),
    # Business intelligence analysts share the data analysts' occupation code and pay.
    # "Business Intelligence Engineer" is Amazon's title for the same job.
    "Data Analyst": r"\bDATA ?ANALYST|\b(?:BUSINESS INTELLIGENCE|BI) (?:ENGINEER|(?:\w+ )?ANALYST)",
    # Also "Sr SW Engineer", "Software Applications Developer" and "Senior Engineer, Software".
    "Software Engineer": (
        r"\bSOFTWARE (?:DEV|ENG)|\bSDE\b|\bSWE\b|\bS ?W (?:DEV|ENG)"
        r"|\bSOFTWARE (?:\w+ ){1,2}(?:ENGINEER|DEVELOPER)\b"
        r"|\b(?:ENGINEER|DEVELOPER) (?:\w+ ){0,2}SOFTWARE\b"
    ),
    "Newer Software Titles": (
        r"\bMEMBER (?:OF )?(?:THE )?TECH|\bFULL ?STACK|\bDEV ?OPS\b|\bDEVSECOPS\b"
        r"|\bSITE RELIAB|\bSRE\b|\bPLATFORM ENG|\b(?:FRONT|BACK) ?END\b|\bCLOUD ENG"
        r"|\bPRODUCTION ENG"
    ),
}
SOFTWARE_ROLES = ["Software Engineer", "Newer Software Titles"]
# Testing is a separate occupation in the government's own classification, so it is left
# out of the software roles and data engineering ("ETL Tester") whatever the title's other
# words.
NOT_TESTING_ROLES = [*SOFTWARE_ROLES, "Data Engineer"]
TESTING = r"\bTEST|\bQA\b|\bQE\b|\bQUALITY|\bSDET\b|\bVALIDATION|\bVERIFICATION"
# Titles also common outside computing (biology, chip design, manufacturing): these need a
# computing occupation code, SOC group 15.
AMBIGUOUS = (
    r"\b(?:APPLIED|RESEARCH) SCIEN|\bMEMBER (?:OF )?(?:THE )?TECH|\bPRODUCTION ENG"
    r"|\b(?:FRONT|BACK) ?END\b"
)
# Every role needs an occupation in management (11), business (13), computing (15),
# engineering (17) or science (19). This removes law degrees ("LLM"), professors of data
# science and sales staff.
OCCUPATION_GROUPS = ["11", "13", "15", "17", "19"]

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
PLAUSIBLE_WAGE = (30_000, 1_000_000)  # a year; salary figures leave out anything outside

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


def title_role(title: pd.Series) -> pd.Series:
    """The first role whose pattern matches each cleaned title; unmatched titles are <NA>."""
    role = pd.Series(pd.NA, index=title.index, dtype="string")
    for name, pattern in ROLE_PATTERNS.items():
        role = role.mask(role.isna() & title.str.contains(pattern, regex=True), name)
    return role


def classify(title: pd.Series, soc_code: pd.Series) -> pd.Series:
    """Assign one role per filing from its title, then check the occupation code agrees."""
    role = title_role(title)
    group = soc_code.str.strip().str[:2].fillna("")
    ambiguous = role.isin(["Applied / Research Scientist", "Newer Software Titles"])
    ambiguous &= title.str.contains(AMBIGUOUS, regex=True) & (group != "15")
    testing = role.isin(NOT_TESTING_ROLES) & title.str.contains(TESTING, regex=True)
    return role.mask(ambiguous | testing | ~group.isin(OCCUPATION_GROUPS))


def annual_wage(amount: pd.Series, unit: pd.Series) -> pd.Series:
    """Yearly pay. A salary filed with the wrong unit ("83,000 an hour") is kept as yearly."""
    yearly = amount * unit.map(PER_YEAR)
    mislabelled = (yearly > PLAUSIBLE_WAGE[1]) & amount.between(*PLAUSIBLE_WAGE)
    return yearly.mask(mislabelled, amount)


def latest_decision(cases: pd.DataFrame) -> pd.DataFrame:
    """Keep each case once. Some quarterly files are cumulative, and a certified case can
    reappear as withdrawn.

    Until FY2019 some of those reappear as plain "Withdrawn". They were certified, so they
    are recorded as "Certified-withdrawn" like the rest.
    """
    cases = cases.sort_values(["decided", "case_number"], kind="stable")
    certified = cases["case_status"].str.startswith("Certified")
    was_certified = certified.groupby(cases["case_number"]).transform("any")
    latest = cases.drop_duplicates("case_number", keep="last").copy()
    reopened = latest["case_status"].eq("Withdrawn") & was_certified.loc[latest.index]
    latest["case_status"] = latest["case_status"].mask(reopened, "Certified-withdrawn")
    return latest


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
    city = df["city"].str.replace(r",.*", "", regex=True).str.replace(r"\s+", " ", regex=True)
    df["city"] = city.str.strip(" .").str.title()  # "SEATTLE, WA" and "Seattle" are one city
    wage = df["wage_from"].str.extract(r"([\d.]+)", expand=False)  # FY2015: "66000 - 70000"
    df["annual_wage"] = annual_wage(pd.to_numeric(wage, errors="coerce"), df["wage_unit"])
    level = df["wage_level"].str.replace("Level ", "")  # "Level II" until FY2019, then "II"
    df["wage_level"] = level.where(level.isin(["I", "II", "III", "IV"]))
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
