# How Data Science Hiring Has Changed Since 2015

[![CCDS Project template](https://img.shields.io/badge/CCDS-Project%20template-328F97?logo=cookiecutter)](https://cookiecutter-data-science.drivendata.org/)

Which data roles are growing, what do they pay, and where are the jobs? This project answers those questions with 1.7 million visa filings for data and software jobs, submitted by US employers from fiscal year 2015 through 2026.

**Key findings**

- **ML and AI roles grew fastest.** Filings rose from 1,300 in FY2019 to 9,186 in FY2026, about seven times as many. Data scientist filings also grew, by 79%.
- **Pay for data scientists has only kept up with inflation.** The median offer was worth $143K in FY2019 and $142K in FY2026, in FY2026 dollars. Software engineers gained 16%.
- **Texas nearly doubled its share of data roles**, from 8% to 15%. California held about a quarter throughout.

## Roles

![Line charts of yearly filings for five data roles](reports/figures/roles.png)

Data engineering is the largest of the five roles, and its filings grew 45% from FY2019 to FY2026. The job title changed much faster than the job. Filings titled "data engineer" more than tripled, from 3,500 to 11,100, while older names for the same work, such as ETL developer and data warehouse developer, fell from 4,800 to 1,000. This project counts both as data engineers. Data analyst filings, which include business intelligence analysts, grew only 13%.

The ML / AI group took off after FY2023. Most of the growth since FY2019 is in titles that name AI: 194 filings in FY2019 and 5,036 in FY2026. Some of these jobs may have carried a software or data science title a few years earlier, so part of the rise could be relabeling.

## Salaries

![Median offered salary by role in FY2019 and FY2026, adjusted for inflation](reports/figures/wages.png)

Applied and research scientists have the highest median offer, at $191K, followed by ML / AI at $174K. Without the inflation adjustment, every role appears to have had a raise. With it, data scientists are offered about the same as in FY2019 and data analysts 4% less.

## Locations

![Share of data-role filings by state in FY2019 and FY2026](reports/figures/states.png)

California is still the largest market, with a quarter of the filings in both years. Texas has moved from third place to second, ahead of Washington and New York.

## Employers

![Parent companies with the most data-role filings in FY2026, split into main and owned companies](reports/figures/employers.png)

Large technology companies lead, but Capital One, CVS Health, Walmart, Deloitte and JPMorgan Chase are also among the top 12.

Employers type their own names, so one company can appear under many spellings and legal entities. This project groups them at two levels: company and parent. The difference matters. LinkedIn accounts for more than a third of the data-role filings of Microsoft, its parent.

## Reading the Data Correctly

![Share of January to June filings made by the end of March, for new hires and all others](reports/figures/timing.png)

**A 2020 rule change looks like a hiring shock.** Until 2019, 97% of first-half filings for new hires arrived by the end of March. In 2020 that dropped to 50%, just as COVID-19 spread. The pandemic is a tempting explanation, but the share never recovered. By 2026 it was down to 15%.

The H-1B lottery explains the pattern better. Employers used to need an approved labor filing for every worker they entered. Since March 2020 they can register first and file [only if the worker is selected](https://www.govinfo.gov/content/pkg/FR-2019-01-31/html/2019-00302.htm). Filings for other hires, such as renewals and job changes, mostly skip the lottery, and they show no such drop.

This also affects totals. The same demand now produces fewer filings, so growth in new hiring across 2020 is probably understated.

**Other limits**

- These are job offers to workers who need an H-1B, H-1B1 or E-3 visa, not all US hiring.
- Each filing counts once, although some cover several workers.
- FY2026 counts are 1% to 2% short. The year ended on September 30, 2026, but filings from its last week were decided in October, and that file is not published yet.
- Employer names are cleaned by rule, and large corporate families are grouped by hand in [`companies.py`](hiring_patterns/companies.py), using ownership on September 30, 2026 for every year. A company is placed under a parent only if the parent controls it. From FY2024 the result can be checked against employer tax IDs, and 99.5% of filings agree. Smaller families may still be split.
- Roles are assigned from job titles, using the rules in [`filings.py`](hiring_patterns/filings.py). A role counts the job, not one title: ETL developers are data engineers, and business intelligence analysts are data analysts. This choice changes some results. Counting only titles that say 'data engineer' would triple that role's growth and make California's share appear to fall. The evidence for each rule is in the [cleaning rules notebook](notebooks/1.1-st-cleaning-rules.ipynb).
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
├── notebooks          <- Data checks, cleaning rules, then the analysis
├── reports/figures    <- Charts used in this README
└── tests
```

## Data Sources

- [LCA disclosure data](https://www.dol.gov/agencies/eta/foreign-labor/performance), US Department of Labor
- [Consumer Price Index (CPI-U)](https://fred.stlouisfed.org/series/CPIAUCSL), US Bureau of Labor Statistics, via FRED
