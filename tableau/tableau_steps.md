# Building the Tableau Public dashboard

Tableau Public Desktop, about 30 minutes, plus a free account to publish.

## 1. Get the clean data

```
python src/clean.py
python src/analysis.py
```

You need two files from `data/processed/`: `fact_sales.csv` and `cohort_retention.csv`.

## 2. Connect

Open Tableau Public, Connect > Text file > `fact_sales.csv`.

Check the field types: `Invoice` and `StockCode` are strings, `InvoiceDate` is date and time, `Revenue` and `UnitPrice` are numbers. Right click `Country` > Geographic Role > Country/Region, otherwise the map stays blank.

## 3. Sheet 1: revenue by month

- `InvoiceDate` to Columns, click the pill > Month (not Year, not exact date), keep it continuous
- `Revenue` to Rows, SUM
- Marks: Line
- Name it "Revenue by month"

## 4. Sheet 2: country map

- `Country` to Detail (it draws a map by itself once the geographic role is set)
- `Revenue` to Colour, SUM
- Marks: Map, filled
- Add a filter on `Country`, exclude United Kingdom, and say so in the title: the UK is 85.7% of revenue and would colour the whole map one shade

## 5. Sheet 3: top products

- `Description` to Rows
- `Revenue` to Columns, SUM
- Sort descending
- Right click `Description` > Filter > Top > by field > Top 10 by Revenue
- Marks: Bar

## 6. Sheet 4: cohort heatmap

- Data > New Data Source > Text file > `cohort_retention.csv`
- `CohortMonth` to Rows, set to discrete (blue pill)
- `CohortIndex` to Columns, discrete
- `Retention` to Colour, AVG, and also to Label, AVG, formatted as a percentage with 0 decimals
- Marks: Square
- Fix the colour range to 0 to 0.6 so the differences are visible

## 7. Sheet 5: the numbers

Tableau does not have a card object, so make one sheet per number and put them on the dashboard:

- Text mark, drag `Revenue` to Text, aggregate SUM. That is total sales.
- Same with a calculated field `Orders = COUNTD([Invoice])` for the order count.
- Same with `AOV = SUM([Revenue]) / COUNTD([Invoice])` for average order value.

## 8. Dashboard

- New Dashboard, size fixed 1200 x 800
- Drag the three numbers across the top, the line and the map in the middle, the products and the cohort heatmap at the bottom
- Add a title and a caption with the date range: December 2009 to 9 December 2011
- Optional: Dashboard > Actions > Filter, so clicking a country filters the other sheets

## 9. Publish

Server > Tableau Public > Save to Tableau Public. Sign in or create the free account, name it "Online Retail II", and save. Tableau publishes an extract, so the CSV does not need to live online.

Copy the link from the browser into the README under Dashboards.

## Checks before you call it done

- Revenue by month totals about 20.05M when you add the months up
- The heatmap has 25 cohort rows and month 0 is 100% for every one
- The map shows Ireland and the Netherlands as the biggest outside the UK
