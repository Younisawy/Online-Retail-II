"""The four charts used in the README and as a preview of the dashboards.

Run after src/analysis.py:

    python src/make_figures.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FIGS = ROOT / "figures"
FIGS.mkdir(exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 150,
    "font.size": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.titleweight": "bold",
})

NAVY = "#1f3864"
ORANGE = "#c55a11"


def monthly_revenue():
    m = pd.read_csv(PROC / "monthly_revenue.csv")
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(m["YearMonth"], m["Revenue"] / 1000, color=NAVY, linewidth=1.8)
    ax.fill_between(m["YearMonth"], m["Revenue"] / 1000, color=NAVY, alpha=0.08)
    step = 3
    ax.set_xticks(range(0, len(m), step))
    ax.set_xticklabels(m["YearMonth"][::step], rotation=45, ha="right")
    ax.set_ylabel("Revenue, thousand GBP")
    ax.set_title("Monthly revenue, Dec 2009 - Dec 2011 (Dec 2011 is 9 days only)")
    fig.tight_layout()
    fig.savefig(FIGS / "monthly_revenue.png")
    plt.close(fig)


def cohort_heatmap():
    c = pd.read_csv(PROC / "cohort_retention.csv")
    pivot = c.pivot(index="CohortMonth", columns="CohortIndex", values="Retention")
    pivot = pivot.iloc[:, :13]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    im = ax.imshow(pivot.values * 100, cmap="Blues", aspect="auto", vmin=0, vmax=60)
    ax.set_xticks(range(pivot.shape[1]))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(len(pivot)))
    ax.set_yticklabels(pivot.index)
    ax.set_xlabel("Months since first order")
    ax.set_ylabel("First order month")
    ax.grid(False)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v = pivot.values[i, j]
            if pd.notna(v):
                ax.text(j, i, f"{v * 100:.0f}", ha="center", va="center",
                        fontsize=6.5, color="white" if v > 0.33 else "#333333")
    ax.set_title("Monthly retention by cohort, % of the cohort ordering again")
    fig.colorbar(im, ax=ax, shrink=0.8, label="% of cohort")
    fig.tight_layout()
    fig.savefig(FIGS / "cohort_retention.png")
    plt.close(fig)


def segments_chart():
    s = pd.read_csv(PROC / "rfm_segments.csv").sort_values("RevenueShare")
    fig, ax = plt.subplots(figsize=(8, 4))
    y = range(len(s))
    ax.barh([i + 0.2 for i in y], s["CustomerShare"] * 100, height=0.38, color="#8faadc", label="% of customers")
    ax.barh([i - 0.2 for i in y], s["RevenueShare"] * 100, height=0.38, color=NAVY, label="% of revenue")
    ax.set_yticks(list(y))
    ax.set_yticklabels(s["Segment"])
    ax.set_xlabel("%")
    ax.set_title("RFM segments: customers vs revenue")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIGS / "rfm_segments.png")
    plt.close(fig)


def countries_chart():
    c = pd.read_csv(PROC / "country_revenue.csv").head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(c["Country"], c["Revenue"] / 1000, color=NAVY)
    ax.set_xlabel("Revenue, thousand GBP")
    ax.set_title("Top 10 countries by revenue (United Kingdom is 85.7% of the total)")
    fig.tight_layout()
    fig.savefig(FIGS / "top_countries.png")
    plt.close(fig)


if __name__ == "__main__":
    monthly_revenue()
    cohort_heatmap()
    segments_chart()
    countries_chart()
    print("figures written:", sorted(p.name for p in FIGS.glob("*.png")))
