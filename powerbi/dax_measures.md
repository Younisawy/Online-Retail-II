# DAX measures for the Power BI report

Paste each block into Power BI as a new measure (Modeling > New measure). Names are used as written below, so later measures can refer to earlier ones.

The model these assume:

```
fact_sales  --- dim_date[Date]        on fact_sales[Date]
            --- dim_customers[CustomerID]
            --- dim_products[StockCode]
```

## The basics

```dax
Total Sales = SUM ( fact_sales[Revenue] )
```

```dax
Total Orders = DISTINCTCOUNT ( fact_sales[Invoice] )
```

```dax
Units Sold = SUM ( fact_sales[Quantity] )
```

```dax
Active Customers = DISTINCTCOUNT ( fact_sales[CustomerID] )
```

```dax
AOV = DIVIDE ( [Total Sales], [Total Orders] )
```

`DIVIDE` returns blank instead of an error when the denominator is zero, which is what you want in a report.

```dax
Sales per Customer = DIVIDE ( [Total Sales], [Active Customers] )
```

## CALCULATE: change the filter, keep the row context

`CALCULATE` runs an expression under a filter you choose. This is the measure that replaces the course's `sales_value YTD`:

```dax
Sales YTD = TOTALYTD ( [Total Sales], dim_date[Date] )
```

Written out with `CALCULATE` instead, so you can see what it does:

```dax
Sales YTD (CALCULATE) =
CALCULATE (
    [Total Sales],
    DATESYTD ( dim_date[Date] )
)
```

## Year on year

```dax
Sales LY = CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( dim_date[Date] ) )
```

```dax
Sales YoY % = DIVIDE ( [Total Sales] - [Sales LY], [Sales LY] )
```

`SAMEPERIODLASTYEAR` needs a marked date table. In the Table view, right click `dim_date` > Mark as date table > pick `Date`.

Note for this data: the file stops on 9 December 2011, so the last month of 2011 will show a huge negative YoY. That is the data, not the measure. Filter the report to complete months, or add a note on the page.

## Month on month

This replaces the course's `sales_value MoM%`:

```dax
Sales PM = CALCULATE ( [Total Sales], DATEADD ( dim_date[Date], -1, MONTH ) )
```

```dax
Sales MoM % = DIVIDE ( [Total Sales] - [Sales PM], [Sales PM] )
```

## Running total

```dax
Running Total =
CALCULATE (
    [Total Sales],
    FILTER ( ALLSELECTED ( dim_date[Date] ), dim_date[Date] <= MAX ( dim_date[Date] ) )
)
```

Put `dim_date[Month]` on the axis and this measure on the chart: every point is the total from the start of the period up to that month.

## Share of total

Share of the whole company for a country:

```dax
Country Share % =
DIVIDE (
    [Total Sales],
    CALCULATE ( [Total Sales], ALLSELECTED ( dim_customers[Country] ) )
)
```

Share of the whole company for one customer:

```dax
Customer Share % =
DIVIDE (
    [Total Sales],
    CALCULATE ( [Total Sales], ALLSELECTED ( dim_customers[CustomerID] ) )
)
```

`ALLSELECTED` keeps the slicers on the page but ignores the row's own filter, which is exactly what "share of total" means.

## Repeat customers, using CALCULATE over a table

```dax
Repeat Customers =
CALCULATE (
    [Active Customers],
    FILTER ( VALUES ( dim_customers[CustomerID] ), [Total Orders] >= 2 )
)
```

```dax
Repeat Rate % = DIVIDE ( [Repeat Customers], [Active Customers] )
```

The `FILTER` runs over the list of customer IDs, and `[Total Orders]` is evaluated for each one, so it keeps only the customers with two orders or more.

## The metric switcher (replaces Selected Metric)

The course dashboard switched between Sales and Net Profit with a field parameter. There is no profit here (the file has no cost column), so the switcher moves between Sales, Orders, AOV and Customers.

1. Home > Enter data, name it `Metric Selector`, one column `Metric`, four rows: Sales, Orders, AOV, Customers.
2. Add a slicer on `Metric Selector[Metric]`.
3. Add the measure:

```dax
Selected Metric Value =
SWITCH (
    SELECTEDVALUE ( 'Metric Selector'[Metric], "Sales" ),
    "Sales", [Total Sales],
    "Orders", [Total Orders],
    "AOV", [AOV],
    "Customers", [Active Customers]
)
```

4. For the card title to follow the slicer, add:

```dax
Metric Title = SELECTEDVALUE ( 'Metric Selector'[Metric], "Sales" )
```

Then Format visual > General > Title > fx > Field value > `Metric Title`. Same idea as the dynamic title exercise: the fx field needs text, which is why `Selected Metric Value` (a number) cannot go there, and `Metric Title` can.
