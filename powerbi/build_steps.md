# Building the Power BI report

Roughly 20 minutes, all in Power BI Desktop on Windows.

## 1. Get the clean data

From the project folder:

```
python src/clean.py
python src/analysis.py
```

That writes `data/processed/fact_sales.csv` and the small tables next to it.

## 2. Import

Home > Get data > Text/CSV, then load each of these:

- `fact_sales.csv`
- `dim_date.csv`
- `dim_customers.csv`
- `dim_products.csv`
- `cohort_retention.csv`

Click Transform Data instead of Load for `fact_sales`, and do one thing in Power Query: select `InvoiceDate`, Add Column > Date > Date Only, rename the new column `Date`, set its type to Date, then Close & Apply. The date column is what connects the fact table to the calendar.

## 3. Model

In Model view, drag these relationships:

- `fact_sales[Date]` to `dim_date[Date]`, many to one
- `fact_sales[CustomerID]` to `dim_customers[CustomerID]`, many to one
- `fact_sales[StockCode]` to `dim_products[StockCode]`, many to one

Mark `dim_date` as the date table (Table view > right click > Mark as date table > `Date`).

Hide `fact_sales[Date]` and `fact_sales[CustomerID]` from Report view so people filter with the dimension tables, not the fact table.

## 4. Measures

Add the measures from `dax_measures.md`. Put them in a separate table if you like (Modeling > New table: `_Measures = {BLANK()}`, then add the measures there) so they are not mixed with the columns.

## 5. Report page

One page, four blocks:

- **Top row, cards:** Total Sales, Total Orders, AOV, Active Customers. Make the first card use `Selected Metric Value` and `Metric Title` with the Metric Selector slicer next to it.
- **Left, line chart:** `dim_date[YearMonth]` on the axis, `Total Sales` and `Running Total` as values. Add `Sales YoY %` to the tooltip.
- **Right, map:** `dim_customers[Country]` as the location, `Total Sales` as the size. Use a filled map and set the visual level filter to exclude the United Kingdom, then say so in the title, because the UK is 85.7% of the revenue and hides everything else.
- **Bottom left, bar chart:** `dim_customers[Segment]` against `Total Sales`, sorted descending. This is the RFM table in picture form.
- **Bottom right, matrix:** import `cohort_retention.csv`, then CohortMonth on rows, CohortIndex on columns, and `Retention` on values with conditional formatting (background colour, minimum 0, maximum 0.6).

Add a slicer on `dim_date[Year]` so the YoY measures have something to compare.

## 6. Save

File > Save as, name it `online_retail.pbix`, and keep it in the repo folder. If the file is under 25 MB you can commit it, otherwise mention it in the README and keep it in a release.

## Checks before you call it done

- Total Sales on the card equals 20,050,665 (or 20.05M), the number in `metrics.json`.
- Selecting 2010 and 2011 in the year slicer changes the YoY measure.
- The UK excluded map shows Ireland and the Netherlands at the top.
- The cohort matrix has 25 rows.
