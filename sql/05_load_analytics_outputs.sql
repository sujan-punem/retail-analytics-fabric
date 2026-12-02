/* =====================================================================
   05_load_analytics_outputs.sql
   Run in: Fabric Warehouse "Retail_Warehouse"
   Run AFTER notebook 02_advanced_analysis (which writes ml_* tables to the Lakehouse).

   Brings the Python results (RFM segments, churn scores, forecast, A/B summary)
   into the Warehouse so the Power BI semantic model has everything in ONE place.
   CTAS = CREATE TABLE AS SELECT  (creates + loads in one statement)
   ===================================================================== */

DROP TABLE IF EXISTS dbo.customer_analytics;
CREATE TABLE dbo.customer_analytics AS
SELECT Customer_ID,
       Recency_Days,
       Lifetime_Orders,
       CAST(Lifetime_Revenue AS DECIMAL(14,2))  AS Lifetime_Revenue,
       R, F, M,
       RFM_Score,
       RFM_Segment,
       CAST(Churn_Probability AS DECIMAL(6,4))  AS Churn_Probability,
       Churn_Risk_Band
FROM Retail_Lakehouse.dbo.ml_customer_segments;

DROP TABLE IF EXISTS dbo.sales_forecast;
CREATE TABLE dbo.sales_forecast AS
SELECT CAST(Month_Start AS DATE)          AS Month_Start,
       CAST(Revenue AS DECIMAL(14,2))     AS Revenue,
       CAST(Lower AS DECIMAL(14,2))       AS Lower_Bound,
       CAST(Upper AS DECIMAL(14,2))       AS Upper_Bound,
       [Type]
FROM Retail_Lakehouse.dbo.ml_sales_forecast;

DROP TABLE IF EXISTS dbo.ab_test_summary;
CREATE TABLE dbo.ab_test_summary AS
SELECT * FROM Retail_Lakehouse.dbo.ml_ab_test_summary;

-- quick check
SELECT RFM_Segment, COUNT(*) AS Customers, SUM(Lifetime_Revenue) AS Revenue
FROM dbo.customer_analytics
GROUP BY RFM_Segment
ORDER BY Revenue DESC;
