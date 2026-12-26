"""Download the Department of Labor's LCA disclosure files to data/external/oflc.

About 3.5 GB in total, so the files stay out of git. Files already present are skipped.
Source: https://www.dol.gov/agencies/eta/foreign-labor/performance
"""

import shutil
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen

from hiring_patterns.config import EXTERNAL_DATA_DIR

OFLC_DIR = EXTERNAL_DATA_DIR / "oflc"
ARCHIVE = "https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/"
CURRENT = "https://www.dol.gov/media/"

URLS = [
    ARCHIVE + "H-1B_Disclosure_Data_FY15_Q4.xlsx",
    ARCHIVE + "H-1B_Disclosure_Data_FY16.xlsx",
    ARCHIVE + "H-1B_Disclosure_Data_FY17.xlsx",
    ARCHIVE + "H-1B_Disclosure_Data_FY2018_EOY.xlsx",
    ARCHIVE + "H-1B_Disclosure_Data_FY2019.xlsx",
    *(
        f"{ARCHIVE}LCA_Disclosure_Data_FY{year}_Q{quarter}.xlsx"
        for year in range(2020, 2026)
        for quarter in range(1, 5)
    ),
    *(f"{CURRENT}LCA_Disclosure_Data_FY2026_Q{quarter}.xlsx" for quarter in range(1, 5)),
]


def download(url: str) -> str:
    """Fetch one file, writing to a temporary name until it is complete."""
    target = OFLC_DIR / url.rsplit("/", 1)[1]
    if target.exists():
        return f"skipped {target.name}"
    partial = target.with_suffix(".part")
    with urlopen(url, timeout=60) as response, partial.open("wb") as out:
        expected = int(response.headers["Content-Length"])
        shutil.copyfileobj(response, out, 1024 * 1024)
    if partial.stat().st_size != expected:
        raise OSError(f"{target.name}: got {partial.stat().st_size} of {expected} bytes")
    partial.replace(target)
    return f"downloaded {target.name}"


def main() -> None:
    OFLC_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for message in pool.map(download, URLS):
            print(message, flush=True)


if __name__ == "__main__":
    main()
