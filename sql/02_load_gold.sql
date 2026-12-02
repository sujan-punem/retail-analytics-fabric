/* =====================================================================
   02_load_gold.sql
   Run in: Fabric Warehouse "Retail_Warehouse"

   Loads Gold tables from the Silver Delta tables in the Lakehouse.
   Fabric lets a Warehouse query a Lakehouse in the same workspace with a
   3-part name:  Retail_Lakehouse.dbo.<table>   (cross-database query)

   Pattern used: TRUNCATE + INSERT ... SELECT  (full reload - simple & safe)
   Schedule this script in the Pipeline after the Silver notebook.
   ===================================================================== */

-- ---------- dim_date ----------
TRUNCATE TABLE dbo.dim_date;
INSERT INTO dbo.dim_date
SELECT Date_Key, [Date], [Year], [Quarter], Month_No, Month_Name, Year_Month,
       Day_Of_Week_No, Day_Name, Is_Weekend, Fiscal_Year, Is_Festive_Season
FROM Retail_Lakehouse.dbo.silver_dim_date;

-- ---------- dim_product ----------
TRUNCATE TABLE dbo.dim_product;
INSERT INTO dbo.dim_product
SELECT Product_ID, Product_Name, Category, Sub_Category, Brand,
       Unit_Cost, List_Price, Price_Band
FROM Retail_Lakehouse.dbo.silver_products;

-- ---------- dim_store ----------
TRUNCATE TABLE dbo.dim_store;
INSERT INTO dbo.dim_store
SELECT Store_ID, Store_Name, City, [State], Region, Store_Type, Open_Date, Manager_Email
FROM Retail_Lakehouse.dbo.silver_stores;

-- ---------- dim_customer (enriched with first purchase -> cohort) ----------
TRUNCATE TABLE dbo.dim_customer;
INSERT INTO dbo.dim_customer
SELECT c.Customer_ID,
       c.Full_Name,
       c.Gender,
       c.Age,
       c.Age_Group,
       c.City,
       c.[State],
       c.Loyalty_Tier,
       c.Signup_Date,
       fp.First_Purchase_Date,
       d.Year_Month AS Cohort_Month
FROM Retail_Lakehouse.dbo.silver_customers AS c
LEFT JOIN (
        SELECT Customer_ID, MIN(Order_Date) AS First_Purchase_Date
        FROM Retail_Lakehouse.dbo.silver_sales
        WHERE Order_Status = 'Completed'
        GROUP BY Customer_ID
     ) AS fp
       ON fp.Customer_ID = c.Customer_ID
LEFT JOIN dbo.dim_date AS d
       ON d.[Date] = fp.First_Purchase_Date;

-- ---------- fact_sales (adds cost & profit from product dimension) ----------
TRUNCATE TABLE dbo.fact_sales;
INSERT INTO dbo.fact_sales
SELECT s.Order_ID,
       s.Line_No,
       d.Date_Key,
       s.Order_Date,
       s.Customer_ID,
       s.Product_ID,
       s.Store_ID,
       s.Channel,
       s.Payment_Method,
       s.Order_Status,
       s.Quantity,
       s.Unit_Price,
       s.Discount_Pct,
       s.Gross_Amount,
       s.Discount_Amount,
       s.Net_Amount,
       CAST(s.Quantity * p.Unit_Cost AS DECIMAL(14,2))                  AS Cost_Amount,
       CAST(s.Net_Amount - (s.Quantity * p.Unit_Cost) AS DECIMAL(14,2)) AS Profit_Amount,
       s.Is_Fulfilled
FROM Retail_Lakehouse.dbo.silver_sales AS s
JOIN dbo.dim_date    AS d ON d.[Date] = s.Order_Date
JOIN dbo.dim_product AS p ON p.Product_ID = s.Product_ID;

-- ---------- fact_campaign ----------
TRUNCATE TABLE dbo.fact_campaign;
INSERT INTO dbo.fact_campaign
SELECT Customer_ID, Campaign_ID, Campaign_Name, Test_Group, Sent_Date,
       Email_Opened, Purchased_30D, Revenue_30D
FROM Retail_Lakehouse.dbo.silver_campaign;

-- ---------- Reconciliation check: Silver vs Gold must match ----------
SELECT 'silver_sales' AS source, COUNT(*) AS row_count, SUM(Net_Amount) AS net_amount
FROM Retail_Lakehouse.dbo.silver_sales
UNION ALL
SELECT 'fact_sales', COUNT(*), SUM(Net_Amount)
FROM dbo.fact_sales;
