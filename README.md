# Online Retail II: from transactions to decisions

Two years of transactions from a UK online gift retailer, December 2009 to December 2011. 1,067,371 lines in the file, 5,852 customers, 43 countries.

I wanted to answer questions a manager would actually ask, and show the work behind each answer: the cleaning, the customer segmentation, the cohort analysis, and the same numbers again in Tableau and Power BI.

Data: [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), UCI Machine Learning Repository. Chen, D. (2012), CC BY 4.0. The company sells gift-ware online and many of its customers are wholesalers, which is why the average order is over 500 pounds.

## Questions

1. How much do we sell, and is it growing?
2. Where does the revenue come from?
3. Who are the customers worth keeping?
4. Do customers come back after their first order?
5. What is missing from the data that would change the answers?

## How the work goes

1. `src/clean.py` turns the two Excel sheets into one clean table and writes down how many rows each rule removed.
2. `src/analysis.py` builds the revenue tables, the RFM segments, the cohorts and `metrics.json` from that table.
3. `src/make_figures.py` draws the four charts in `figures/`.
4. `notebooks/online_retail_analysis.ipynb` walks through the same analysis, with the output of every step in the notebook.
5. The same cleaned data is loaded into Tableau and published, and into Power BI with Power Query steps and DAX measures.
6. Every number in this README comes from `data/processed/metrics.json`, so the text and the code cannot drift apart.

## What is in the repo

```
src/
  clean.py          Excel to clean CSVs, with every removed row counted
  analysis.py       RFM, cohorts, revenue tables, metrics.json
  make_figures.py   the four charts in figures/
notebooks/
  online_retail_analysis.ipynb    the same analysis as a walkthrough
powerbi/
  online_retail_ii.pbix   the report and the measures
  dax_measures.md   the DAX measures, ready to paste
  build_steps.md    how to build the report
tableau/
  online_retail_ii.twb    the workbook behind the published dashboard
  tableau_steps.md  how to build the dashboard
figures/            the four charts from the analysis
images/             screenshots of the two dashboards
data/processed/     the small outputs of the two scripts: cleaning_steps,
                    data_quality, monthly_revenue, country_revenue,
                    product_revenue, rfm_segments, cohort_retention,
                    retention_curve, metrics.json and the dim_ tables
```

Not in the repo: `data/online_retail_II.xlsx` (45 MB, the raw download) and `data/processed/fact_sales.csv` (95 MB, one row per clean line). `src/clean.py` rebuilds both from the UCI file, so nothing here depends on a file you cannot get.

## Cleaning

The raw file has two yearly sheets. I stacked them and applied five rules, counting the rows removed at each step:

| Step | Rows left | Removed |
| --- | ---: | ---: |
| Raw rows, both sheets | 1,067,371 | |
| Drop exact duplicates | 1,055,238 | 12,133 |
| Drop cancellations (invoice starts with C) | 1,035,805 | 19,433 |
| Drop non-product stock codes | 1,030,930 | 4,875 |
| Drop quantity 0 or less | 1,027,504 | 3,426 |
| Drop price 0 or less | 1,024,825 | 2,679 |

The non-product codes are postage, manual adjustments, bank charges, gift vouchers, samples and test items. They are real rows in the file, but they are not sales of a product, and keeping them would inflate the product analysis.

Two things I did not throw away:

- **Cancellations.** 19,433 lines, worth 1,526,668 pounds of negative value in the raw file. They are out of the sales analysis but they are a finding of their own: about 7% of the gross value gets cancelled.
- **Rows with no customer ID.** 22.8% of the rows carry 13.3% of the revenue and no customer. They count towards revenue and country totals, and they are excluded from RFM and cohorts, because you cannot follow a customer you cannot identify.

## The numbers

- 1,024,825 clean lines, 39,516 invoices, 5,852 identified customers, 4,877 products, 43 countries
- 20,050,665 pounds of revenue over 11,367,747 units
- average order value 507.41 pounds, average 6.25 orders per customer
- the United Kingdom is 85.7% of revenue. EIRE 3.1%, Netherlands 2.7%, Germany 1.9%, France 1.6%
- 72.4% of customers ordered more than once, and those customers are 96.8% of the identified revenue
- 2010 against 2011, same window (1 January to 9 December, because the file stops on 9 December 2011): 9,314,142 against 9,273,154. That is **-0.4%**, so the business did not grow in the second year
- best month November 2011 at 1,452,113 pounds, worst February 2011 at 507,783. Sales build from September and peak in November: the customers are stocking up for Christmas
- top products by revenue: Regency Cake Stand 3 Tier (344,069), White Hanging Heart T-Light Holder (262,768), Jumbo Bag Red White Spotty (183,136)

![Monthly revenue](figures/monthly_revenue.png)

December 2011 is nine days of data, not a collapse in sales. Every month comparison in this repo uses the same 1 January to 9 December window.

## Who the customers are

RFM scores each customer on three things: how recently they ordered, how often they order, and how much they spend. Each is cut into five equal groups and scored 1 to 5, then the scores become segments with a few readable rules in `assign_segment`.

| Segment | Customers | % of customers | Revenue | % of revenue | Avg orders |
| --- | ---: | ---: | ---: | ---: | ---: |
| Champions | 1,280 | 21.9% | 11,833,074 | 68.1% | 17.1 |
| Loyal customers | 1,132 | 19.3% | 2,549,267 | 14.7% | 5.9 |
| Can't lose them | 234 | 4.0% | 964,833 | 5.6% | 9.0 |
| At risk | 596 | 10.2% | 670,224 | 3.9% | 3.4 |
| Hibernating | 1,511 | 25.8% | 630,259 | 3.6% | 1.3 |
| New / promising | 447 | 7.6% | 412,672 | 2.4% | 1.5 |
| Needs attention | 383 | 6.5% | 206,280 | 1.2% | 1.4 |
| Others | 269 | 4.6% | 110,259 | 0.6% | 3.2 |

![RFM segments](figures/rfm_segments.png)

One fifth of the customers bring two thirds of the money. The other side is the 234 customers in "Can't lose them" and the 596 "At risk": together 830 accounts, 9.4% of the revenue, and the only place a retention plan would pay for itself.

## Do they come back

A cohort is the customers whose first order happened in the same month. Retention is how many of them order again one month later, two months later, and so on. Month 0 is always 100%, it is the first purchase itself.

![Cohort retention](figures/cohort_retention.png)

Across all 25 monthly cohorts, about 23% of a cohort orders again in month 1, and that level holds at month 3 (24.6%), month 6 (21.9%) and month 12 (22.4%). It does not fade, which says this is a repeat-purchase business, not a leaky one. The best cohort is the first one, December 2009, at 35% in month 1.

## Dashboards

The same cleaned data goes into two dashboards.

### Tableau

[Online Retail II on Tableau Public](https://public.tableau.com/app/profile/younis.mohammed/viz/OnlineRetailII-RevenueCustomersRetention/Dashboard1): the three headline numbers, revenue by month, a country map, revenue by product, and the cohort heatmap.

![Tableau dashboard](images/tableau-dashboard.png)

The map leaves the United Kingdom out on purpose. At 85.7% of revenue it would colour the whole thing one shade and hide every other market. The workbook is `tableau/online_retail_ii.twb` and it reads the two CSVs in `data/processed`, so run `clean.py` and `analysis.py` before you open it. The build steps are in `tableau/tableau_steps.md`.

### Power BI

Three cards, monthly revenue with year on year in the tooltip, and the top ten countries by revenue.

![Power BI dashboard](images/powerbi-dashboard.png)

The same UK problem shows up in the country chart: the UK bar is the chart, and the other nine are slivers. That is the honest picture of where the money is, and it is why the country view on its own is not much use without the UK removed.

The file is `powerbi/online_retail_ii.pbix`, and the measures in it are `Total Revenue`, `Total Orders`, `AOV`, `Revenue LY` (`CALCULATE` with `SAMEPERIODLASTYEAR` on the marked date table) and `YoY %` (`DIVIDE`). The full set of measures with notes is in `powerbi/dax_measures.md`, and `powerbi/build_steps.md` rebuilds the report from the CSVs.

#### Power Query

Two columns had to be fixed before any measure would work:

- `InvoiceDate` arrived as text in the form `2009-12-01 07:45:00` and would not convert with the locale, so I added a custom column that builds a date from the year, month and day part of the text and set it to Date. That column is what joins the fact table to the calendar.
- `Revenue` arrived as text, so `SUM` returned nothing until I set it to decimal.

The model is `fact_sales` to `dim_customers` and `fact_sales` to `dim_date`, both many to one, with `dim_date` marked as the date table. I brought `dim_products` in at first and dropped it: the product description already sits in `fact_sales`, and after removing duplicate stock codes the table added nothing to the report.

There is no profit measure in either dashboard, because the file has no cost column. Net profit needs a cost table joined on stock code, and inventing one would be worse than leaving it out.

## What I would do differently

- **Join a cost table.** Revenue and margin are different conversations, and a retailer wants margin.
- **Fix the guest rows.** 13.3% of revenue has no customer attached, so every customer number here describes 87% of the business.
- **Model returns properly.** Cancellations are 7% of gross value and I only removed them. They deserve their own table and a reason code.
- **Add product categories.** Stock codes are the only product dimension in the file, so "which category sells" cannot be answered.
- **Watch the seasonality before comparing months.** Two Decembers and two Novembers carry the peak, and a month to month chart without that context lies.

## How to run it

```
pip install -r requirements.txt
```

Put `online_retail_II.xlsx` in `data/`, then:

```
python src/clean.py        # Excel to CSVs, about 2 minutes
python src/analysis.py     # RFM, cohorts, metrics.json
python src/make_figures.py # charts
jupyter notebook notebooks/online_retail_analysis.ipynb
```

`data/processed/metrics.json` holds every number used in this README. The small tables in `data/processed/` are already committed, so you can read the outputs without running anything; only `fact_sales.csv` and the raw Excel file have to be rebuilt.
