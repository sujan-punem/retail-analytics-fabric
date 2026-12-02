/* =====================================================================
   03_views.sql
   Run in: Fabric Warehouse "Retail_Warehouse"

   Reusable reporting VIEWS. Views hide complex SQL from report users and
   keep business logic in one place.
   Revenue rule used everywhere: only 'Completed' orders count as revenue.
   ===================================================================== */

-- 1. Monthly KPIs with Month-over-Month and Year-over-Year growth (window functions: LAG)
CREATE OR ALTER VIEW dbo.vw_monthly_kpis AS
WITH monthly AS (
    SELECT d.Year_Month,
           d.[Year],
           d.Month_No,
           SUM(f.Net_Amount)               AS Revenue,
           SUM(f.Profit_Amount)            AS Profit,
           COUNT(DISTINCT f.Order_ID)      AS Orders,
           COUNT(DISTINCT f.Customer_ID)   AS Active_Customers
    FROM dbo.fact_sales f
    JOIN dbo.dim_date d ON d.Date_Key = f.Date_Key
    WHERE f.Order_Status = 'Completed'
    GROUP BY d.Year_Month, d.[Year], d.Month_No
)
SELECT Year_Month,
       [Year],
       Month_No,
       Revenue,
       Profit,
       Orders,
       Active_Customers,
       CAST(Revenue / NULLIF(Orders, 0) AS DECIMAL(12,2))                         AS Avg_Order_Value,
       CAST(Profit * 100.0 / NULLIF(Revenue, 0) AS DECIMAL(6,2))                  AS Profit_Margin_Pct,
       LAG(Revenue, 1)  OVER (ORDER BY [Year], Month_No)                          AS Revenue_Prev_Month,
       LAG(Revenue, 12) OVER (ORDER BY [Year], Month_No)                          AS Revenue_Same_Month_LY,
       CAST((Revenue - LAG(Revenue, 12) OVER (ORDER BY [Year], Month_No)) * 100.0
            / NULLIF(LAG(Revenue, 12) OVER (ORDER BY [Year], Month_No), 0) AS DECIMAL(8,2)) AS YoY_Growth_Pct,
       SUM(Revenue) OVER (PARTITION BY [Year] ORDER BY Month_No
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)      AS Revenue_YTD
FROM monthly;
GO

-- 2. Store performance by year with rank inside region (RANK + PARTITION BY)
CREATE OR ALTER VIEW dbo.vw_store_yearly AS
WITH y AS (
    SELECT s.Store_ID, s.Store_Name, s.Region, d.[Year],
           SUM(f.Net_Amount)          AS Revenue,
           SUM(f.Profit_Amount)       AS Profit,
           COUNT(DISTINCT f.Order_ID) AS Orders
    FROM dbo.fact_sales f
    JOIN dbo.dim_store s ON s.Store_ID = f.Store_ID
    JOIN dbo.dim_date  d ON d.Date_Key = f.Date_Key
    WHERE f.Order_Status = 'Completed'
    GROUP BY s.Store_ID, s.Store_Name, s.Region, d.[Year]
)
SELECT y.*,
       LAG(Revenue) OVER (PARTITION BY Store_ID ORDER BY [Year]) AS Revenue_LY,
       CAST((Revenue - LAG(Revenue) OVER (PARTITION BY Store_ID ORDER BY [Year])) * 100.0
            / NULLIF(LAG(Revenue) OVER (PARTITION BY Store_ID ORDER BY [Year]), 0) AS DECIMAL(8,2)) AS YoY_Growth_Pct,
       RANK() OVER (PARTITION BY Region, [Year] ORDER BY Revenue DESC) AS Rank_In_Region
FROM y;
GO

-- 3. Product Pareto (80/20): cumulative share of revenue (running total)
CREATE OR ALTER VIEW dbo.vw_product_pareto AS
WITH p AS (
    SELECT pr.Product_ID, pr.Product_Name, pr.Category,
           SUM(f.Net_Amount) AS Revenue
    FROM dbo.fact_sales f
    JOIN dbo.dim_product pr ON pr.Product_ID = f.Product_ID
    WHERE f.Order_Status = 'Completed'
    GROUP BY pr.Product_ID, pr.Product_Name, pr.Category
)
SELECT Product_ID, Product_Name, Category, Revenue,
       ROW_NUMBER() OVER (ORDER BY Revenue DESC) AS Revenue_Rank,
       CAST(SUM(Revenue) OVER (ORDER BY Revenue DESC, Product_ID
                               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 100.0
            / SUM(Revenue) OVER () AS DECIMAL(6,2)) AS Cumulative_Revenue_Pct,
       CASE WHEN SUM(Revenue) OVER (ORDER BY Revenue DESC, Product_ID
                                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 1.0
                 / SUM(Revenue) OVER () <= 0.80 THEN 'A - Top 80%'
            WHEN SUM(Revenue) OVER (ORDER BY Revenue DESC, Product_ID
                                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 1.0
                 / SUM(Revenue) OVER () <= 0.95 THEN 'B - Next 15%'
            ELSE 'C - Bottom 5%' END AS ABC_Class
FROM p;
GO

-- 4. Cohort retention: for each first-purchase month, how many customers came back N months later
CREATE OR ALTER VIEW dbo.vw_cohort_retention AS
WITH activity AS (
    SELECT DISTINCT f.Customer_ID, d.[Year] * 12 + d.Month_No AS Month_Index
    FROM dbo.fact_sales f
    JOIN dbo.dim_date d ON d.Date_Key = f.Date_Key
    WHERE f.Order_Status = 'Completed'
),
first_month AS (
    SELECT Customer_ID, MIN(Month_Index) AS Cohort_Index
    FROM activity
    GROUP BY Customer_ID
),
cohort_size AS (
    SELECT Cohort_Index, COUNT(*) AS Cohort_Customers
    FROM first_month
    GROUP BY Cohort_Index
)
SELECT CONCAT(CAST((fm.Cohort_Index - 1) / 12 AS VARCHAR(4)), '-',
              RIGHT(CONCAT('0', CAST((fm.Cohort_Index - 1) % 12 + 1 AS VARCHAR(2))), 2)) AS Cohort_Month,
       a.Month_Index - fm.Cohort_Index                         AS Months_Since_First,
       cs.Cohort_Customers,
       COUNT(DISTINCT a.Customer_ID)                           AS Active_Customers,
       CAST(COUNT(DISTINCT a.Customer_ID) * 100.0 / cs.Cohort_Customers AS DECIMAL(6,2)) AS Retention_Pct
FROM activity a
JOIN first_month fm ON fm.Customer_ID = a.Customer_ID
JOIN cohort_size cs ON cs.Cohort_Index = fm.Cohort_Index
GROUP BY fm.Cohort_Index, a.Month_Index - fm.Cohort_Index, cs.Cohort_Customers;
GO
