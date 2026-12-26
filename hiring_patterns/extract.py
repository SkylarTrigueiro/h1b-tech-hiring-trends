"""Convert the disclosure workbooks to Parquet files that share one set of columns.

Reads data/external/oflc/*.xlsx and writes data/external/oflc_parquet/*.parquet, keeping
every occupation. Workbooks are streamed because some hold a million rows. Values stay as
text here; types are fixed downstream.
"""

import time
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
from lxml import etree

from hiring_patterns.config import EXTERNAL_DATA_DIR
from hiring_patterns.download import OFLC_DIR

PARQUET_DIR = EXTERNAL_DATA_DIR / "oflc_parquet"
SHEET = "xl/worksheets/sheet1.xml"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

# Our column -> the names it has had in different years. FY2019 lists up to ten worksites;
# the first is used, matching the primary worksite reported in other years.
COLUMNS = {
    "case_number": ["CASE_NUMBER"],
    "case_status": ["CASE_STATUS"],
    "submitted": ["CASE_SUBMITTED", "RECEIVED_DATE"],
    "decided": ["DECISION_DATE"],
    "visa_class": ["VISA_CLASS"],
    "job_title": ["JOB_TITLE"],
    "soc_code": ["SOC_CODE"],
    "soc_title": ["SOC_NAME", "SOC_TITLE"],
    "full_time": ["FULL_TIME_POSITION"],
    "start_date": ["EMPLOYMENT_START_DATE", "PERIOD_OF_EMPLOYMENT_START_DATE", "BEGIN_DATE"],
    "workers": ["TOTAL WORKERS", "TOTAL_WORKERS", "TOTAL_WORKER_POSITIONS"],
    "new_employment": ["NEW_EMPLOYMENT"],  # FY2017 onward
    "continued_employment": ["CONTINUED_EMPLOYMENT"],
    "change_previous_employment": ["CHANGE_PREVIOUS_EMPLOYMENT"],
    "new_concurrent_employment": ["NEW_CONCURRENT_EMPLOYMENT", "NEW_CONCURRENT_EMP"],
    "change_employer": ["CHANGE_EMPLOYER"],
    "amended_petition": ["AMENDED_PETITION"],
    "employer": ["EMPLOYER_NAME"],
    "employer_fein": ["EMPLOYER_FEIN"],  # tax ID, FY2024 onward; used to check name cleaning
    "naics_code": ["NAIC_CODE", "NAICS_CODE"],
    "city": ["WORKSITE_CITY", "WORKSITE_CITY_1"],
    "state": ["WORKSITE_STATE", "WORKSITE_STATE_1"],
    "wage_from": ["WAGE_RATE_OF_PAY", "WAGE_RATE_OF_PAY_FROM", "WAGE_RATE_OF_PAY_FROM_1"],
    "wage_to": ["WAGE_RATE_OF_PAY_TO", "WAGE_RATE_OF_PAY_TO_1"],
    "wage_unit": ["WAGE_UNIT_OF_PAY", "WAGE_UNIT_OF_PAY_1"],
    "wage_level": ["PW_WAGE_LEVEL", "PW_WAGE_LEVEL_1"],
}
OPTIONAL = {
    "new_employment",
    "continued_employment",
    "change_previous_employment",
    "new_concurrent_employment",
    "change_employer",
    "amended_petition",
    "employer_fein",
    "wage_to",
    "wage_level",
}


def iter_elements(workbook: zipfile.ZipFile, part: str, tag: str):
    """Yield elements from a workbook part, freeing each one after use."""
    with workbook.open(part) as stream:
        for _, element in etree.iterparse(stream, tag=NS + tag):
            yield element
            element.clear()
            while element.getprevious() is not None:
                del element.getparent()[0]


def cell_text(cell, strings: list[str]) -> str | None:
    if cell.get("t") == "inlineStr":
        return "".join(cell.itertext())
    value = cell.findtext(NS + "v")
    return strings[int(value)] if cell.get("t") == "s" and value else value


def column_letters(cell) -> str:
    return cell.get("r").rstrip("0123456789")


def match_columns(header: dict[str, str]) -> dict[str, str]:
    """Map spreadsheet letters to our column names, failing if a required one is absent."""
    letters = {name.strip(): letter for letter, name in header.items() if name}
    found = {}
    for column, aliases in COLUMNS.items():
        letter = next((letters[alias] for alias in aliases if alias in letters), None)
        if letter:
            found[letter] = column
        elif column not in OPTIONAL:
            raise ValueError(f"no column for {column!r} among {sorted(letters)}")
    return found


def read_workbook(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(path) as workbook:
        strings = []
        if "xl/sharedStrings.xml" in workbook.namelist():
            strings = [
                "".join(text.text or "" for text in item.iter(NS + "t"))
                for item in iter_elements(workbook, "xl/sharedStrings.xml", "si")
            ]
        rows = iter_elements(workbook, SHEET, "row")
        wanted = match_columns({column_letters(c): cell_text(c, strings) for c in next(rows)})
        data = {column: [] for column in COLUMNS}
        for row in rows:
            record = {}
            for cell in row:
                column = wanted.get(column_letters(cell))
                if column:
                    record[column] = cell_text(cell, strings)
            if record.get("case_number"):  # sheets are padded with blank rows
                for column, values in data.items():
                    values.append(record.get(column))
    return pd.DataFrame(data, dtype="string")


def convert(path: Path) -> str:
    target = PARQUET_DIR / f"{path.stem}.parquet"
    if target.exists():
        return f"skipped {path.name}"
    started = time.perf_counter()
    df = read_workbook(path)
    partial = target.with_suffix(".part")
    df.to_parquet(partial, index=False)
    partial.replace(target)
    return f"{path.name}: {len(df):,} rows in {time.perf_counter() - started:.0f}s"


def main() -> None:
    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    paths = sorted(OFLC_DIR.glob("*.xlsx"), key=lambda p: p.stat().st_size, reverse=True)
    with ProcessPoolExecutor(max_workers=8) as pool:
        for job in as_completed([pool.submit(convert, path) for path in paths]):
            print(job.result(), flush=True)


if __name__ == "__main__":
    main()
