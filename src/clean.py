"""Clean the Online Retail II data and save the tables used by the analysis.

Run from the project root:

    python src/clean.py

Input:  data/online_retail_II.xlsx  (both sheets, 2009-2010 and 2010-2011)
Output: data/processed/fact_sales.csv, dim_date.csv, dim_products.csv,
        cleaning_steps.csv
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "online_retail_II.xlsx"
OUT = ROOT / "data" / "processed"

# Stock codes that are not products: postage, manual adjustments, bank charges,
# samples, gift vouchers, tests. Real product codes are 5 digits plus an
# optional letter (85123A) or a few extra digits for sets.
PRODUCT_CODE = r"^\d{5}[A-Za-z]{0,2}$"


def load_raw(path=RAW):
    """Read both yearly sheets and stack them.

    openpyxl takes a couple of minutes on the full file; the calamine engine
    (pip install python-calamine) reads it in seconds. Use it if it is there.
    """
    try:
        import python_calamine  # noqa: F401
        engine = "calamine"
    except ImportError:
        engine = "openpyxl"
    sheets = pd.read_excel(path, sheet_name=None, engine=engine)
    frames = []
    for name, df in sheets.items():
        df = df.copy()
        df["Sheet"] = name
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    raw["Invoice"] = raw["Invoice"].astype(str)
    raw["StockCode"] = raw["StockCode"].astype(str)
    return raw


def clean(raw):
    """Apply the cleaning rules and return (clean_df, steps_df, quality_df)."""
    steps = []

    def record(step, rows, notes=""):
        steps.append({"step": step, "rows_left": len(rows), "rows_removed": 0, "notes": notes})

    df = raw.copy()
    record("0. raw rows (both sheets)", df)

    before = len(df)
    df = df.drop_duplicates()
    record("1. drop exact duplicate rows", df, f"{before - len(df)} duplicates")

    before = len(df)
    df = df[~df["Invoice"].str.upper().str.startswith("C")]
    record("2. drop cancellations (invoice starts with C)", df, f"{before - len(df)} rows")

    before = len(df)
    df = df[df["StockCode"].str.match(PRODUCT_CODE, na=False)]
    record("3. drop non-product stock codes", df, f"{before - len(df)} rows (postage, adjustments, charges, vouchers, tests)")

    before = len(df)
    df = df[df["Quantity"] > 0]
    record("4. drop Quantity <= 0", df, f"{before - len(df)} rows")

    before = len(df)
    df = df[df["Price"] > 0]
    record("5. drop Price <= 0", df, f"{before - len(df)} rows (free items, errors)")

    before = len(df)
    df = df[df["InvoiceDate"].notna()]
    record("6. drop rows without a date", df, f"{before - len(df)} rows")

    df = df.copy()
    df["Revenue"] = (df["Quantity"] * df["Price"]).round(2)
    df["Customer ID"] = df["Customer ID"].astype("Int64")
    df["Description"] = df["Description"].fillna("").str.strip()

    missing_customers = df["Customer ID"].isna()
    steps.append({
        "step": "7. keep rows with no Customer ID",
        "rows_left": len(df),
        "rows_removed": 0,
        "notes": (f"{int(missing_customers.sum()):,} rows ({missing_customers.mean():.1%}) have no customer id "
                  f"and {df.loc[missing_customers, 'Revenue'].sum() / df['Revenue'].sum():.1%} of revenue; "
                  "kept for revenue totals, excluded from customer analysis"),
    })

    # numbers that only the raw data can show (cancellations, missing ids)
    cancellations = raw[raw["Invoice"].str.upper().str.startswith("C")]
    quality = pd.DataFrame([
        {"check": "rows in the two sheets", "value": f"{len(raw):,}"},
        {"check": "date range", "value": f"{raw['InvoiceDate'].min():%Y-%m-%d} to {raw['InvoiceDate'].max():%Y-%m-%d}"},
        {"check": "cancellation rows (invoice starts with C)", "value": f"{len(cancellations):,}"},
        {"check": "value of cancelled lines", "value": f"{(cancellations['Quantity'] * cancellations['Price']).sum():,.2f}"},
        {"check": "rows without a Customer ID", "value": f"{int(raw['Customer ID'].isna().sum()):,}"},
    ])

    steps_df = pd.DataFrame(steps)
    # rows_removed column is easier to read filled in
    for i in range(1, len(steps_df)):
        steps_df.loc[i, "rows_removed"] = steps_df.loc[i - 1, "rows_left"] - steps_df.loc[i, "rows_left"]
    return df, steps_df, quality


def build_dimensions(df):
    """Small tables that make the Power BI model easier to read."""
    dates = pd.DataFrame({"Date": pd.date_range(df["InvoiceDate"].min().normalize(),
                                                df["InvoiceDate"].max().normalize(), freq="D")})
    dates["Year"] = dates["Date"].dt.year
    dates["Quarter"] = "Q" + dates["Date"].dt.quarter.astype(str)
    dates["Month"] = dates["Date"].dt.month
    dates["MonthName"] = dates["Date"].dt.strftime("%b")
    dates["YearMonth"] = dates["Date"].dt.strftime("%Y-%m")
    dates["Weekday"] = dates["Date"].dt.day_name()

    products = (df.groupby("StockCode")
                  .agg(Description=("Description", "first"),
                       UnitsSold=("Quantity", "sum"),
                       Revenue=("Revenue", "sum"))
                  .reset_index())
    return dates, products


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    raw = load_raw()
    df, steps, quality = clean(raw)

    fact = df.rename(columns={"Customer ID": "CustomerID", "Price": "UnitPrice"})
    fact = fact[["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate",
                 "UnitPrice", "Revenue", "CustomerID", "Country"]]
    fact = fact.sort_values(["InvoiceDate", "Invoice"]).reset_index(drop=True)
    fact.to_csv(OUT / "fact_sales.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")

    dates, products = build_dimensions(df)
    dates.to_csv(OUT / "dim_date.csv", index=False, date_format="%Y-%m-%d")
    products.to_csv(OUT / "dim_products.csv", index=False)
    steps.to_csv(OUT / "cleaning_steps.csv", index=False)
    quality.to_csv(OUT / "data_quality.csv", index=False)

    print(steps.to_string(index=False))
    print()
    print(f"fact rows: {len(fact):,}")
    print(f"invoices: {fact['Invoice'].nunique():,}")
    print(f"customers with an id: {fact['CustomerID'].nunique():,}")
    print(f"products: {fact['StockCode'].nunique():,}")
    print(f"countries: {fact['Country'].nunique()}")
    print(f"date range: {fact['InvoiceDate'].min()} -> {fact['InvoiceDate'].max()}")
    print(f"revenue: {fact['Revenue'].sum():,.2f}")


if __name__ == "__main__":
    main()
