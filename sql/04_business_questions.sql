/* =====================================================================
   04_business_questions.sql
   Run in: Fabric Warehouse "Retail_Warehouse"

   10 business questions answered in SQL - this is exactly the kind of thing
   you get asked in data analyst interviews. Try writing each one yourself
   BEFORE reading the answer.
   ===================================================================== */

-- Q1. Total revenue, profit, orders and average order value per year
SELECT d.[Year],
       SUM(f.Net_Amount)                                         AS Revenue,
       SUM(f.Profit_Amount)                                      AS Profit,
       COUNT(DISTINCT f.Order_ID)                                AS Orders,
       CAST(SUM(f.Net_Amount) / COUNT(DISTINCT f.Order_ID) AS DECIMAL(12,2)) AS AOV
FROM dbo.fact_sales f
JOIN dbo.dim_date d ON d.Date_Key = f.Date_Key
WHERE f.Order_Status = 'Completed'
GROUP BY d.[Year]
ORDER BY d.[Year];

-- Q2. Which stores declined in 2025 vs 2024?  (uses the view from 03_views.sql)
SELECT Store_Name, Region, Revenue_LY AS Revenue_2024, Revenue AS Revenue_2025, YoY_Growth_Pct
FROM dbo.vw_store_yearly
WHERE [Year] = 2025 AND YoY_Growth_Pct < 0
ORDER BY YoY_Growth_Pct;

-- Q3. Top 3 products by revenue in EACH category  (ROW_NUMBER + PARTITION BY)
WITH ranked AS (
    SELECT p.Category, p.Product_Name,
           SUM(f.Net_Amount) AS Revenue,
           ROW_NUMBER() OVER (PARTITION BY p.Category ORDER BY SUM(f.Net_Amount) DESC) AS rn
    FROM dbo.fact_sales f
    JOIN dbo.dim_product p ON p.Product_ID = f.Product_ID
    WHERE f.Order_Status = 'Completed'
    GROUP BY p.Category, p.Product_Name
)
SELECT Category, rn AS Rank_No, Product_Name, Revenue
FROM ranked
WHERE rn <= 3
ORDER BY Category, rn;

-- Q4. Category profit margin - which categories make money vs drive volume?
SELECT p.Category,
       SUM(f.Net_Amount)    AS Revenue,
       SUM(f.Profit_Amount) AS Profit,
       CAST(SUM(f.Profit_Amount) * 100.0 / SUM(f.Net_Amount) AS DECIMAL(6,2)) AS Margin_Pct,
       SUM(f.Quantity)      AS Units_Sold
FROM dbo.fact_sales f
JOIN dbo.dim_product p ON p.Product_ID = f.Product_ID
WHERE f.Order_Status = 'Completed'
GROUP BY p.Category
ORDER BY Margin_Pct DESC;

-- Q5. Online vs In-Store share of revenue by year (conditional aggregation)
SELECT d.[Year],
       SUM(CASE WHEN f.Channel = 'Online'   THEN f.Net_Amount ELSE 0 END) AS Online_Revenue,
       SUM(CASE WHEN f.Channel = 'In-Store' THEN f.Net_Amount ELSE 0 END) AS InStore_Revenue,
       CAST(SUM(CASE WHEN f.Channel = 'Online' THEN f.Net_Amount ELSE 0 END) * 100.0
            / SUM(f.Net_Amount) AS DECIMAL(6,2))                           AS Online_Share_Pct
FROM dbo.fact_sales f
JOIN dbo.dim_date d ON d.Date_Key = f.Date_Key
WHERE f.Order_Status = 'Completed'
GROUP BY d.[Year]
ORDER BY d.[Year];

-- Q6. Does a bigger discount actually sell more?  Average quantity per line by discount level
SELECT Discount_Pct,
       COUNT(*)                                   AS Lines,
       CAST(AVG(Quantity * 1.0) AS DECIMAL(6,2))  AS Avg_Qty,
       CAST(SUM(Profit_Amount) * 100.0 / SUM(Net_Amount) AS DECIMAL(6,2)) AS Margin_Pct
FROM dbo.fact_sales
WHERE Order_Status = 'Completed'
GROUP BY Discount_Pct
ORDER BY Discount_Pct;

-- Q7. Return & cancellation rate by category (which products disappoint customers?)
SELECT p.Category,
       COUNT(DISTINCT f.Order_ID) AS Orders,
       CAST(COUNT(DISTINCT CASE WHEN f.Order_Status = 'Returned' THEN f.Order_ID END) * 100.0
            / COUNT(DISTINCT f.Order_ID) AS DECIMAL(6,2)) AS Return_Rate_Pct,
       CAST(COUNT(DISTINCT CASE WHEN f.Order_Status = 'Cancelled' THEN f.Order_ID END) * 100.0
            / COUNT(DISTINCT f.Order_ID) AS DECIMAL(6,2)) AS Cancel_Rate_Pct
FROM dbo.fact_sales f
JOIN dbo.dim_product p ON p.Product_ID = f.Product_ID
GROUP BY p.Category
ORDER BY Return_Rate_Pct DESC;

-- Q8. Customers who bought in 2024 but NOT in 2025 (lost customers)  - anti-join with NOT EXISTS
SELECT COUNT(*) AS Lost_Customers
FROM (SELECT DISTINCT Customer_ID FROM dbo.fact_sales
      WHERE Order_Status = 'Completed' AND Order_Date BETWEEN '2024-01-01' AND '2024-12-31') c24
WHERE NOT EXISTS (SELECT 1 FROM dbo.fact_sales f
                  WHERE f.Customer_ID = c24.Customer_ID
                    AND f.Order_Status = 'Completed'
                    AND f.Order_Date >= '2025-01-01');

-- Q9. Average days between purchases per loyalty tier  (LAG over a customer's own orders)
WITH orders AS (
    SELECT DISTINCT Customer_ID, Order_ID, Order_Date
    FROM dbo.fact_sales
    WHERE Order_Status = 'Completed'
),
gaps AS (
    SELECT Customer_ID,
           DATEDIFF(day, LAG(Order_Date) OVER (PARTITION BY Customer_ID ORDER BY Order_Date, Order_ID),
                    Order_Date) AS Days_Since_Prev
    FROM orders
)
SELECT c.Loyalty_Tier,
       CAST(AVG(g.Days_Since_Prev * 1.0) AS DECIMAL(8,1)) AS Avg_Days_Between_Orders
FROM gaps g
JOIN dbo.dim_customer c ON c.Customer_ID = g.Customer_ID
WHERE g.Days_Since_Prev IS NOT NULL
GROUP BY c.Loyalty_Tier
ORDER BY Avg_Days_Between_Orders;

-- Q10. Festive season (Oct-Dec) vs rest of year - share of annual revenue
SELECT d.[Year],
       CAST(SUM(CASE WHEN d.Is_Festive_Season = 1 THEN f.Net_Amount ELSE 0 END) * 100.0
            / SUM(f.Net_Amount) AS DECIMAL(6,2)) AS Festive_Share_Pct
FROM dbo.fact_sales f
JOIN dbo.dim_date d ON d.Date_Key = f.Date_Key
WHERE f.Order_Status = 'Completed'
GROUP BY d.[Year]
ORDER BY d.[Year];
