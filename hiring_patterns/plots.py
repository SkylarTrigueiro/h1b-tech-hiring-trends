"""Draw every chart in reports/figures."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

from hiring_patterns import analysis
from hiring_patterns.config import FIGURES_DIR

BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED, GRID, AXIS, CONTEXT = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#b0b0b0"
BASELINE = 2019  # last full fiscal year before the lottery rule change
SOURCE = "Source: US Department of Labor, LCA disclosure data. Certified filings."

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 11,
        "text.color": INK,
        "axes.edgecolor": AXIS,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "lines.linewidth": 2,
        "lines.solid_capstyle": "round",
    }
)


def header(fig, title: str, subtitle: str, note: str = "") -> None:
    """Place title, subtitle and source at fixed distances from the figure's edges."""
    height = fig.get_figheight()
    fig.text(0.02, 1 - 0.18 / height, title, size=15, weight="semibold", va="top")
    fig.text(0.02, 1 - 0.50 / height, subtitle, size=11, color=MUTED, va="top")
    fig.text(0.02, 0.12 / height, f"{SOURCE} {note}".strip(), size=8.5, color=MUTED)


def end_dot(ax, x, y, color) -> None:
    ax.plot(x, y, "o", color=color, ms=8, mec="white", mew=2, zorder=4, clip_on=False)


def plot_roles(filings: pd.DataFrame):
    counts = analysis.filings_by_role(filings)[analysis.DATA_ROLES]
    fig, axes = plt.subplots(1, 5, figsize=(12, 4), sharey=True)
    for ax, role in zip(axes, counts):
        series = counts[role]
        ax.plot(series.index, series, color=BLUE)
        end_dot(ax, series.index[-1], series.iloc[-1], BLUE)
        ax.annotate(
            f"{series.iloc[-1]:,}",
            (series.index[-1], series.iloc[-1]),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            weight="semibold",
        )
        ax.set_title(role.replace(" / Research", " /\nResearch"), size=11, loc="left")
        ax.set_xticks([2015, 2020, 2026])
        ax.set_xlim(2014.5, 2027.2)
        ax.grid(axis="y")
    axes[0].set_ylim(0, 13_000)
    axes[0].set_yticks(range(0, 12_001, 4_000))
    axes[0].yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f}K" if v else "0")
    fig.subplots_adjust(left=0.045, right=0.985, top=0.70, bottom=0.17, wspace=0.12)
    header(
        fig,
        "Visa filings for data roles",
        "Filings per fiscal year (October to September)",
        "FY2026 is 1% to 2% short: its last week of filings is not published yet.",
    )
    return fig


def dumbbell(ax, start: pd.Series, end: pd.Series, fmt) -> None:
    """One row per item, from a gray start dot to a blue end dot."""
    span = max(start.max(), end.max())
    for row, item in enumerate(end.index):
        a, b = start[item], end[item]
        ax.plot([a, b], [row, row], color=GRID, lw=3, zorder=1)
        ax.plot(a, row, "o", color=CONTEXT, ms=9, mec="white", mew=1.5, zorder=3)
        ax.plot(b, row, "o", color=BLUE, ms=10, mec="white", mew=1.5, zorder=4)
        rising = b >= a
        gap = span * 0.018
        after, before = ("left", "right") if rising else ("right", "left")
        ax.text(
            b + (gap if rising else -gap), row, fmt(b), va="center", ha=after, weight="semibold"
        )
        ax.text(a - (gap if rising else -gap), row, fmt(a), va="center", ha=before, color=MUTED)
    ax.set_yticks(range(len(end)), end.index, color=INK)
    ax.set_ylim(len(end) - 0.5, -0.5)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)


def year_legend(fig, first: int, last: int, top: float) -> None:
    handles = [
        Line2D([], [], marker="o", ls="", ms=8, color=color, label=f"FY{year}")
        for color, year in ((CONTEXT, first), (BLUE, last))
    ]
    fig.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.012, top),
        ncols=2,
        frameon=False,
        handletextpad=0.1,
        columnspacing=1.2,
    )


def plot_wages(filings: pd.DataFrame):
    wages = analysis.median_wages(filings)
    end = wages.loc[2026].sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    dumbbell(ax, wages.loc[BASELINE], end, lambda v: f"${v / 1000:.0f}K")
    ax.set_xlim(80_000, 205_000)
    fig.subplots_adjust(left=0.27, right=0.97, top=0.76, bottom=0.09)
    header(
        fig,
        "Median offered salary by role, adjusted for inflation",
        "Annual base wage in FY2026 dollars",
        "Inflation: CPI-U, Bureau of Labor Statistics.",
    )
    year_legend(fig, BASELINE, 2026, 0.86)
    return fig


def plot_states(filings: pd.DataFrame):
    shares = analysis.state_shares(analysis.data_roles(filings))
    end = shares.loc[2026].nlargest(8)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    dumbbell(ax, shares.loc[BASELINE], end, lambda v: f"{v:.0f}%")
    ax.set_xlim(-3, 48)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.76, bottom=0.09)
    header(fig, "Where data roles are located", "Share of data-role filings by worksite state")
    year_legend(fig, BASELINE, 2026, 0.86)
    return fig


def plot_employers(filings: pd.DataFrame):
    counts = analysis.top_parents(analysis.data_roles(filings), 2026)
    main, owned = counts["Main company"], counts["Owned companies"]
    fig, ax = plt.subplots(figsize=(9, 5.4))
    bar = {"height": 0.55, "edgecolor": "white", "linewidth": 1.5}
    ax.barh(counts.index, main, color=BLUE, label="Main company", **bar)
    ax.barh(counts.index, owned, left=main, color=ORANGE, label="Companies it owns", **bar)
    for row, total in enumerate(main + owned):
        ax.text(total + 25, row, f"{total:,}", va="center")
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", labelcolor=INK)
    fig.subplots_adjust(left=0.16, right=0.93, top=0.80, bottom=0.07)
    fig.legend(
        loc="upper left",
        bbox_to_anchor=(0.012, 0.88),
        ncols=2,
        frameon=False,
        handlelength=1,
        handleheight=1,
        columnspacing=1.4,
    )
    header(
        fig,
        "Parent companies filing for the most data roles",
        "Filings in FY2026, for example LinkedIn within Microsoft and Waymo within Alphabet",
    )
    return fig


def plot_timing(filings: pd.DataFrame):
    shares = analysis.first_quarter_share(analysis.data_roles(filings))
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.axvline(2019.5, color=MUTED, lw=1.5, ls=(0, (6, 4)))
    ax.text(
        2019.6, 97, "Lottery registration begins\n(March 2020)", color=MUTED, va="top", size=10
    )
    for name, color in (("New hires", BLUE), ("All others", ORANGE)):
        series = shares[name]
        ax.plot(series.index, series, color=color)
        end_dot(ax, series.index[-1], series.iloc[-1], color)
        ax.text(2026.2, series.iloc[-1], f"{name}, {series.iloc[-1]:.0f}%", va="center")
    ax.set_xlim(2016.8, 2027.9)
    ax.set_xticks(range(2017, 2027))
    ax.set_ylim(0, 105)
    ax.set_yticks(range(0, 101, 25))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y")
    fig.subplots_adjust(left=0.07, right=0.98, top=0.80, bottom=0.15)
    header(
        fig,
        "A 2020 rule change moved filings for new hires into spring",
        "Of data-role filings made January to June, the share made by the end of March",
    )
    return fig


FIGURES = {
    "roles": plot_roles,
    "wages": plot_wages,
    "states": plot_states,
    "employers": plot_employers,
    "timing": plot_timing,
}


def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    filings = analysis.load()
    for name, draw in FIGURES.items():
        fig = draw(filings)
        fig.savefig(FIGURES_DIR / f"{name}.png", dpi=160, facecolor="white")
        plt.close(fig)
        print(f"wrote {name}.png")


if __name__ == "__main__":
    main()
