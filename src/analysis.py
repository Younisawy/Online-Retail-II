"""RFM segments, cohorts and the revenue tables used by the dashboards.

Run after src/clean.py, from the project root:

    python src/analysis.py

Input:  data/processed/fact_sales.csv
Output: data/processed/dim_customers.csv, rfm_segments.csv,
        cohort_retention.csv, monthly_revenue.csv, country_revenue.csv,
        product_revenue.csv, metrics.json
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"


# ---------------------------------------------------------------- loading

def load_sales():
    sales = pd.read_csv(PROC / "fact_sales.csv", parse_dates=["InvoiceDate"])
    sales["CustomerID"] = sales["CustomerID"].astype("Int64")
    return sales


# ---------------------------------------------------------------- RFM

def rfm_table(sales):
    """One row per customer with Recency, Frequency, Monetary and scores 1-5."""
    cust = sales.dropna(subset=["CustomerID"]).copy()
    snapshot = cust["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)

    rfm = (cust.groupby("CustomerID")
               .agg(Recency=("InvoiceDate", lambda s: (snapshot - s.max()).days),
                    Frequency=("Invoice", "nunique"),
                    Monetary=("Revenue", "sum"),
                    FirstPurchase=("InvoiceDate", "min"),
                    LastPurchase=("InvoiceDate", "max"),
                    Country=("Country", lambda s: s.mode().iat[0]))
               .reset_index())

    # rank() first so tied values do not make qcut fail on the many
    # customers who bought exactly once or twice
    rfm["R"] = pd.qcut(rfm["Recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["F"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M"] = pd.qcut(rfm["Monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["RFMScore"] = rfm["R"].astype(str) + rfm["F"].astype(str) + rfm["M"].astype(str)
    rfm["Segment"] = rfm.apply(assign_segment, axis=1)
    rfm["Monetary"] = rfm["Monetary"].round(2)
    return rfm.sort_values("Monetary", ascending=False).reset_index(drop=True)


def assign_segment(row):
    """Plain rules on the 1-5 scores. Order matters: first match wins."""
    r, f, m = row["R"], row["F"], row["M"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 3 and m >= 3:
        return "Loyal customers"
    if r >= 4 and f <= 2:
        return "New / promising"
    if r == 3 and f <= 2:
        return "Needs attention"
    if r <= 2 and f >= 4 and m >= 4:
        return "Can't lose them"
    if r <= 2 and f >= 3:
        return "At risk"
    if r <= 2 and f <= 2:
        return "Hibernating"
    return "Others"


def segment_summary(rfm):
    total_rev = rfm["Monetary"].sum()
    out = (rfm.groupby("Segment")
              .agg(Customers=("CustomerID", "count"),
                   Revenue=("Monetary", "sum"),
                   AvgOrders=("Frequency", "mean"),
                   AvgRecencyDays=("Recency", "mean"))
              .reset_index())
    out["CustomerShare"] = out["Customers"] / out["Customers"].sum()
    out["RevenueShare"] = out["Revenue"] / total_rev
    out["Revenue"] = out["Revenue"].round(2)
    out["AvgOrders"] = out["AvgOrders"].round(2)
    out["AvgRecencyDays"] = out["AvgRecencyDays"].round(0)
    return out.sort_values("Revenue", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------- cohorts

def cohort_table(sales):
    """Monthly retention: of the customers who first bought in month X, how
    many bought again in month X+1, X+2, ..."""
    cust = sales.dropna(subset=["CustomerID"]).copy()
    cust["InvoiceMonth"] = cust["InvoiceDate"].dt.to_period("M")
    first = cust.groupby("CustomerID")["InvoiceMonth"].min().rename("CohortMonth")
    cust = cust.join(first, on="CustomerID")
    cust["CohortIndex"] = ((cust["InvoiceMonth"].dt.year - cust["CohortMonth"].dt.year) * 12
                           + (cust["InvoiceMonth"].dt.month - cust["CohortMonth"].dt.month))

    counts = (cust.groupby(["CohortMonth", "CohortIndex"])["CustomerID"]
                  .nunique().reset_index(name="Customers"))
    sizes = counts.loc[counts["CohortIndex"] == 0].set_index("CohortMonth")["Customers"]
    counts["CohortSize"] = counts["CohortMonth"].map(sizes)
    counts["Retention"] = (counts["Customers"] / counts["CohortSize"]).round(4)
    counts["CohortMonth"] = counts["CohortMonth"].astype(str)
    return counts


def retention_curve(cohorts):
    """Average retention per month index, weighted by cohort size."""
    # each cohort contributes its size once per month index, so summing the
    # two columns gives a size-weighted average retention
    curve = (cohorts.groupby("CohortIndex")[["CohortSize", "Customers"]]
                    .sum()
                    .reset_index())
    curve["Retention"] = (curve["Customers"] / curve["CohortSize"]).round(4)
    return curve


# ---------------------------------------------------------------- revenue tables

def revenue_tables(sales):
    monthly = (sales.assign(YearMonth=sales["InvoiceDate"].dt.to_period("M").astype(str))
                    .groupby("YearMonth")
                    .agg(Revenue=("Revenue", "sum"),
                         Orders=("Invoice", "nunique"),
                         Customers=("CustomerID", "nunique"),
                         Units=("Quantity", "sum"))
                    .reset_index())
    monthly["AOV"] = (monthly["Revenue"] / monthly["Orders"]).round(2)
    monthly["Revenue"] = monthly["Revenue"].round(2)

    country = (sales.groupby("Country")
                    .agg(Revenue=("Revenue", "sum"),
                         Orders=("Invoice", "nunique"),
                         Customers=("CustomerID", "nunique"))
                    .reset_index()
                    .sort_values("Revenue", ascending=False))
    country["RevenueShare"] = (country["Revenue"] / country["Revenue"].sum()).round(4)
    country["Revenue"] = country["Revenue"].round(2)

    product = (sales.groupby("StockCode")
                    .agg(Description=("Description", "first"),
                         Units=("Quantity", "sum"),
                         Revenue=("Revenue", "sum"),
                         Orders=("Invoice", "nunique"))
                    .reset_index()
                    .sort_values("Revenue", ascending=False))
    product["Revenue"] = product["Revenue"].round(2)
    return monthly, country, product


# ---------------------------------------------------------------- metrics

def build_metrics(sales, rfm, segments, cohorts, curve, monthly, country, product, quality):
    cust = sales.dropna(subset=["CustomerID"])
    orders_per_customer = cust.groupby("CustomerID")["Invoice"].nunique()
    repeat_customers = int((orders_per_customer >= 2).sum())
    repeat_revenue = cust[cust["CustomerID"].isin(orders_per_customer[orders_per_customer >= 2].index)]["Revenue"].sum()

    # like-for-like YoY: the data ends on 9 December, so compare 1 Jan - 9 Dec
    def window(year):
        m = sales[(sales["InvoiceDate"] >= f"{year}-01-01") & (sales["InvoiceDate"] <= f"{year}-12-09")]
        return m["Revenue"].sum()

    y2010, y2011 = window(2010), window(2011)

    seg = segments.set_index("Segment")
    curve_idx = curve.set_index("CohortIndex")

    # first full month of data is partial (December 2009 starts on the 1st, fine),
    # last month is partial (December 2011 stops on the 9th)
    monthly_complete = monthly[~monthly["YearMonth"].isin(["2009-12", "2011-12"])]
    best_month = monthly_complete.loc[monthly_complete["Revenue"].idxmax()]
    worst_month = monthly_complete.loc[monthly_complete["Revenue"].idxmin()]

    # cohorts with at least 100 customers so the average is not one person
    big_cohorts = cohorts[cohorts["CohortIndex"] == 1].query("CohortSize >= 100")
    best_cohort = big_cohorts.loc[big_cohorts["Retention"].idxmax()]

    metrics = {
        "date_range": f"{sales['InvoiceDate'].min():%Y-%m-%d} to {sales['InvoiceDate'].max():%Y-%m-%d}",
        "fact_rows": int(len(sales)),
        "invoices": int(sales["Invoice"].nunique()),
        "customers": int(sales["CustomerID"].nunique()),
        "products": int(sales["StockCode"].nunique()),
        "countries": int(sales["Country"].nunique()),
        "revenue": round(float(sales["Revenue"].sum()), 2),
        "units": int(sales["Quantity"].sum()),
        "aov": round(float(sales["Revenue"].sum() / sales["Invoice"].nunique()), 2),
        "orders_per_customer": round(float(orders_per_customer.mean()), 2),
        "repeat_customers": repeat_customers,
        "repeat_rate": round(repeat_customers / len(orders_per_customer), 4),
        "repeat_revenue_share": round(float(repeat_revenue / cust["Revenue"].sum()), 6),
        "one_time_customers": int(len(orders_per_customer) - repeat_customers),
        "missing_customer_rows_share": round(float(sales["CustomerID"].isna().mean()), 6),
        "missing_customer_revenue_share": round(float(sales.loc[sales["CustomerID"].isna(), "Revenue"].sum() / sales["Revenue"].sum()), 6),
        "uk_revenue_share": round(float(country.loc[country["Country"] == "United Kingdom", "RevenueShare"].iloc[0]), 6),
        "top5_countries": country.head(5)[["Country", "Revenue", "RevenueShare"]].to_dict("records"),
        "yoy_2010": round(float(y2010), 2),
        "yoy_2011": round(float(y2011), 2),
        "yoy_growth_like_for_like": round(float(y2011 / y2010 - 1), 6),
        "best_month": {"month": best_month["YearMonth"], "revenue": float(best_month["Revenue"])},
        "worst_month": {"month": worst_month["YearMonth"], "revenue": float(worst_month["Revenue"])},
        "champions": {
            "customers": int(seg.loc["Champions", "Customers"]),
            "customer_share": round(float(seg.loc["Champions", "CustomerShare"]), 4),
            "revenue_share": round(float(seg.loc["Champions", "RevenueShare"]), 4),
        },
        "retention": {str(i): round(float(curve_idx.loc[i, "Retention"]), 4) for i in [1, 2, 3, 6, 12] if i in curve_idx.index},
        "best_cohort_m1": {"cohort": best_cohort["CohortMonth"], "retention": float(best_cohort["Retention"])},
        "cohorts_count": int(cohorts["CohortMonth"].nunique()),
        "top_products": product.head(5)[["StockCode", "Description", "Revenue", "Units"]].to_dict("records"),
        "quality": quality.to_dict("records"),
    }
    return metrics


def main():
    sales = load_sales()
    rfm = rfm_table(sales)
    segments = segment_summary(rfm)
    cohorts = cohort_table(sales)
    curve = retention_curve(cohorts)
    monthly, country, product = revenue_tables(sales)
    quality = pd.read_csv(PROC / "data_quality.csv")

    rfm.to_csv(PROC / "dim_customers.csv", index=False, date_format="%Y-%m-%d")
    segments.to_csv(PROC / "rfm_segments.csv", index=False)
    cohorts.to_csv(PROC / "cohort_retention.csv", index=False)
    curve.to_csv(PROC / "retention_curve.csv", index=False)
    monthly.to_csv(PROC / "monthly_revenue.csv", index=False)
    country.to_csv(PROC / "country_revenue.csv", index=False)
    product.head(100).to_csv(PROC / "product_revenue.csv", index=False)

    metrics = build_metrics(sales, rfm, segments, cohorts, curve, monthly, country, product, quality)
    (PROC / "metrics.json").write_text(json.dumps(metrics, indent=2))

    print(json.dumps(metrics, indent=2))
    print("\nsegments")
    print(segments.to_string(index=False))
    print("\nretention curve (first 13 months)")
    print(curve.head(13).to_string(index=False))
    print("\nmonthly")
    print(monthly.to_string(index=False))


if __name__ == "__main__":
    main()
