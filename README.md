# How Data Science Hiring Has Changed Since 2015

[![CCDS Project template](https://img.shields.io/badge/CCDS-Project%20template-328F97?logo=cookiecutter)](https://cookiecutter-data-science.drivendata.org/)

Which data roles are growing, what do they pay, and where are the jobs? This project answers those questions with 1.6 million visa filings for data and software jobs, submitted by US employers from fiscal year 2015 through 2026.

**Key findings**

- **ML and AI roles grew fastest.** Filings rose from 1,302 in FY2019 to 9,264 in FY2026, about seven times as many. Data scientist filings also grew, by 79%.
- **Pay for data scientists has only kept up with inflation.** The median offer was worth $142K in both FY2019 and FY2026, in FY2026 dollars. Software engineers gained 17%, and data engineers lost 9%.
- **Texas doubled its share of data roles**, from 7% to 15%, while California's fell from 32% to 26%.

## Roles

![Line charts of yearly filings for five data roles](reports/figures/roles.png)

Data engineer filings more than tripled from FY2019 to FY2026 and now outnumber data scientist filings. Data analyst filings grew only 13%.

The ML / AI group took off after FY2023. Most of the growth since FY2019 is in titles that name AI: 195 filings in FY2019 and 5,105 in FY2026. Some of these jobs may have carried a software or data science title a few years earlier, so part of the rise could be relabeling.

## Salaries

![Median offered salary by role in FY2019 and FY2026, adjusted for inflation](reports/figures/wages.png)

Applied and research scientists have the highest median offer, at $192K, followed by ML / AI at $173K. Without the inflation adjustment, every role appears to have had a raise. With it, data analysts and data engineers are being offered less than in FY2019.

## Locations

![Share of data-role filings by state in FY2019 and FY2026](reports/figures/states.png)

California is still the largest market, but Texas has moved from fourth place to second, ahead of New York and Washington.

## Employers

![Parent companies with the most data-role filings in FY2026, split into main and owned companies](reports/figures/employers.png)

Large technology companies lead, but Capital One, Walmart, CVS Health, Deloitte and JPMorgan Chase are also among the top 12.

Employers type their own names, so one company can appear under many spellings and legal entities. This project groups them at two levels: company and parent. The difference matters. LinkedIn files for more data roles than the rest of Microsoft, its parent.

## Reading the Data Correctly

![Share of January to June filings made by the end of March, for new hires and all others](reports/figures/timing.png)

**A 2020 rule change looks like a hiring shock.** Until 2019, 97% of first-half filings for new hires arrived by the end of March. In 2020 that dropped to 54%, just as COVID-19 spread. The pandemic is a tempting explanation, but the share never recovered. By 2026 it was down to 15%.

The H-1B lottery explains the pattern better. Employers used to need an approved labor filing for every worker they entered. Since March 2020 they can register first and file [only if the worker is selected](https://www.govinfo.gov/content/pkg/FR-2019-01-31/html/2019-00302.htm). Filings for other hires, such as renewals and job changes, mostly skip the lottery, and they show no such drop.

This also affects totals. The same demand now produces fewer filings, so growth in new hiring across 2020 is probably understated.

**Other limits**

- These are job offers to workers who need an H-1B, H-1B1 or E-3 visa, not all US hiring.
- Each filing counts once, although some cover several workers.
- Employer names are cleaned by rule, and large corporate families are grouped by hand in [`companies.py`](hiring_patterns/companies.py), using ownership at the end of FY2026. Smaller families may still be split.
- Roles are assigned from job titles, using the rules in [`filings.py`](hiring_patterns/filings.py).
- Salaries are the base wage offered, or the low end when a range was given. They exclude bonuses and stock.

## How It Works

1. **Download** 33 workbooks (3.5 GB) from the [Department of Labor](https://www.dol.gov/agencies/eta/foreign-labor/performance).
2. **Extract** 7.6 million rows into one consistent set of columns. The source layout changed several times.
3. **Clean** the filings: remove about 620,000 repeated cases, standardize dates, states and pay periods, and group job titles into seven roles.
4. **Analyze** certified filings and draw every chart from code.

## Getting Started

With [uv](https://docs.astral.sh/uv/) installed:

```
uv sync                                  # install dependencies
uv run python -m hiring_patterns.plots   # redraw the charts
uv run pytest                            # run the tests
uv run jupyter lab                       # open the notebooks
```

The cleaned dataset is included. To rebuild it from the official files:

```
uv run python -m hiring_patterns.download
uv run python -m hiring_patterns.extract
uv run python -m hiring_patterns.filings
```

## Project Organization

```
├── data
│   ├── raw            <- Consumer price index
│   ├── external       <- Official filings (downloaded, not in git)
│   └── processed      <- Cleaned filings used by the analysis
├── hiring_patterns    <- Source code
│   ├── download.py    <- Fetches the official workbooks
│   ├── extract.py     <- Maps every year's layout to one set of columns
│   ├── filings.py     <- Removes repeats, cleans values, assigns roles
│   ├── companies.py   <- Groups employer names by company and parent
│   ├── analysis.py    <- Summary table behind each chart
│   └── plots.py       <- Draws the charts
├── notebooks          <- Data checks, then the analysis
├── reports/figures    <- Charts used in this README
└── tests
```

## Data Sources

- [LCA disclosure data](https://www.dol.gov/agencies/eta/foreign-labor/performance), US Department of Labor
- [Consumer Price Index (CPI-U)](https://fred.stlouisfed.org/series/CPIAUCSL), US Bureau of Labor Statistics, via FRED
