# Power BI Semantic Model

## Option A: Fabric (Direct Lake), the main project path
1. Open **Retail_Warehouse**, go to **Reporting**, then **New semantic model**.
2. Name it `UrbanCart Retail Model` and tick these tables:
   `dim_date, dim_customer, dim_product, dim_store, fact_sales, fact_campaign, customer_analytics, sales_forecast, ab_test_summary`
3. The model opens in the web modeling view. Do the steps below there.

> **Direct Lake** means Power BI reads the Delta/Parquet files in OneLake directly. It's as fast as Import mode, with no scheduled refresh copy, and always as fresh as DirectQuery. It's a key DP-600 topic.

## Option B: Power BI Desktop with CSVs (practice without Fabric)
1. Run `python scripts/local_pipeline.py` and `python notebooks/02_advanced_analysis.py`.
2. In Power BI Desktop, go to **Get Data**, then **Text/CSV**, and load every file in `data/gold/` except the `vw_*` files and `business_questions_answers.txt`.
   Rename the queries `ml_customer_segments` to `customer_analytics`, `ml_sales_forecast` to `sales_forecast`, and `ml_ab_test_summary` to `ab_test_summary`. The DAX below uses those names.
3. In **Power Query**, check the data types: dates should be *Date*, amounts *Fixed decimal*, and the `Is_*` columns *True/False*.

---

## Relationships (star schema)

| From (many side) | To (one side) | Cardinality | Cross-filter |
|---|---|---|---|
| fact_sales[Date_Key] | dim_date[Date_Key] | Many-to-one | Single |
| fact_sales[Customer_ID] | dim_customer[Customer_ID] | Many-to-one | Single |
| fact_sales[Product_ID] | dim_product[Product_ID] | Many-to-one | Single |
| fact_sales[Store_ID] | dim_store[Store_ID] | Many-to-one | Single |
| fact_campaign[Customer_ID] | dim_customer[Customer_ID] | Many-to-one | Single |
| customer_analytics[Customer_ID] | dim_customer[Customer_ID] | One-to-one | Both |
| sales_forecast[Month_Start] | dim_date[Date] | Many-to-one | Single |

`ab_test_summary` stays **disconnected**. It's a small results table for cards.

```
                 dim_date
                    │
dim_customer ── fact_sales ── dim_product
  │   │             │
  │   │          dim_store
  │   └── customer_analytics (1:1)
  └── fact_campaign
```

## Model hygiene (interviewers look for this)
- **Mark as date table**: select `dim_date`, choose *Mark as date table*, and pick the column `Date`.
- **Sort by column**: `Month_Name` by `Month_No`, and `Day_Name` by `Day_Of_Week_No`.
- **Hide** every key column in the fact tables (`Date_Key`, `Customer_ID`, `Product_ID`, `Store_ID`) so users slice by the dimensions.
- **Hide** the raw numeric columns (`Net_Amount`, `Profit_Amount`, ...) once measures exist, so people use measures and not implicit sums.
- **Data categories**: set `dim_store[City]` to *City* and `dim_store[State]` to *State or Province* so maps work.
- **Display folders** for measures: `1 Sales`, `2 Time Intelligence`, `3 Customers`, `4 Products`, `5 Campaign`, `6 Forecast`, `7 UI Helpers`.
- Create a `_Measures` table (*Enter data*, one empty column, then delete the column) and keep every measure there.
- **Format strings**: currency with the ₹ symbol, percentages to 1 decimal place.

## Field parameters and what-if parameters (Power BI Desktop: Modeling tab)
- **Field parameter `Metric Selector`** with `[Revenue]`, `[Profit]`, `[Orders]`, `[AOV]`, `[Active Customers]`. Put it in a slicer, and the chart switches metric.
- **Field parameter `Breakdown By`** with `dim_store[Region]`, `dim_product[Category]`, `fact_sales[Channel]`, `dim_customer[Age_Group]`.
- **Numeric range parameter `Top N`** from 5 to 30, step 5, default 10. It's used by `[Is In Top N]`.
- **Numeric range parameter `Discount Change %`** from -10 to 10, step 1, default 0. It's used by the what-if profit measure.
