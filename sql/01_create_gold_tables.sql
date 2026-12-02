/* =====================================================================
   01_create_gold_tables.sql
   Run in: Fabric Warehouse "Retail_Warehouse"  (New SQL query)

   GOLD layer = STAR SCHEMA
                     dim_date
                        |
   dim_customer --- fact_sales --- dim_product
                        |
                    dim_store
   + fact_campaign (A/B test, linked to dim_customer)

   Rules of a star schema:
   - FACT tables hold numbers/events (one row per order line)
   - DIMENSION tables hold descriptions (who / what / where / when)
   - Facts join to dims through keys; dims never join to each other
   ===================================================================== */

DROP TABLE IF EXISTS dbo.dim_date;
CREATE TABLE dbo.dim_date (
    Date_Key            INT          NOT NULL,   -- 20250131
    [Date]              DATE         NOT NULL,
    [Year]              INT          NOT NULL,
    [Quarter]           VARCHAR(2)   NOT NULL,
    Month_No            INT          NOT NULL,
    Month_Name          VARCHAR(3)   NOT NULL,
    Year_Month          VARCHAR(7)   NOT NULL,
    Day_Of_Week_No      INT          NOT NULL,
    Day_Name            VARCHAR(3)   NOT NULL,
    Is_Weekend          BIT          NOT NULL,
    Fiscal_Year         VARCHAR(4)   NOT NULL,
    Is_Festive_Season   BIT          NOT NULL
);

DROP TABLE IF EXISTS dbo.dim_customer;
CREATE TABLE dbo.dim_customer (
    Customer_ID         VARCHAR(10)  NOT NULL,
    Full_Name           VARCHAR(100) NULL,
    Gender              VARCHAR(10)  NULL,
    Age                 INT          NULL,
    Age_Group           VARCHAR(10)  NULL,
    City                VARCHAR(50)  NULL,
    [State]             VARCHAR(50)  NULL,
    Loyalty_Tier        VARCHAR(10)  NULL,
    Signup_Date         DATE         NULL,
    First_Purchase_Date DATE         NULL,
    Cohort_Month        VARCHAR(7)   NULL     -- month of first purchase, for cohort analysis
);

DROP TABLE IF EXISTS dbo.dim_product;
CREATE TABLE dbo.dim_product (
    Product_ID          VARCHAR(10)  NOT NULL,
    Product_Name        VARCHAR(100) NOT NULL,
    Category            VARCHAR(30)  NOT NULL,
    Sub_Category        VARCHAR(30)  NOT NULL,
    Brand               VARCHAR(30)  NOT NULL,
    Unit_Cost           DECIMAL(12,2) NOT NULL,
    List_Price          DECIMAL(12,2) NOT NULL,
    Price_Band          VARCHAR(20)  NOT NULL
);

DROP TABLE IF EXISTS dbo.dim_store;
CREATE TABLE dbo.dim_store (
    Store_ID            VARCHAR(10)  NOT NULL,
    Store_Name          VARCHAR(60)  NOT NULL,
    City                VARCHAR(50)  NOT NULL,
    [State]             VARCHAR(50)  NOT NULL,
    Region              VARCHAR(10)  NOT NULL,
    Store_Type          VARCHAR(20)  NOT NULL,
    Open_Date           DATE         NOT NULL,
    Manager_Email       VARCHAR(100) NOT NULL   -- used for Row-Level Security
);

DROP TABLE IF EXISTS dbo.fact_sales;
CREATE TABLE dbo.fact_sales (
    Order_ID            VARCHAR(12)   NOT NULL,
    Line_No             INT           NOT NULL,
    Date_Key            INT           NOT NULL,
    Order_Date          DATE          NOT NULL,
    Customer_ID         VARCHAR(10)   NOT NULL,
    Product_ID          VARCHAR(10)   NOT NULL,
    Store_ID            VARCHAR(10)   NOT NULL,
    Channel             VARCHAR(10)   NOT NULL,
    Payment_Method      VARCHAR(20)   NOT NULL,
    Order_Status        VARCHAR(12)   NOT NULL,
    Quantity            INT           NOT NULL,
    Unit_Price          DECIMAL(12,2) NOT NULL,
    Discount_Pct        DECIMAL(5,2)  NOT NULL,
    Gross_Amount        DECIMAL(14,2) NOT NULL,
    Discount_Amount     DECIMAL(14,2) NOT NULL,
    Net_Amount          DECIMAL(14,2) NOT NULL,
    Cost_Amount         DECIMAL(14,2) NOT NULL,
    Profit_Amount       DECIMAL(14,2) NOT NULL,
    Is_Fulfilled        BIT           NOT NULL
);

DROP TABLE IF EXISTS dbo.fact_campaign;
CREATE TABLE dbo.fact_campaign (
    Customer_ID         VARCHAR(10)   NOT NULL,
    Campaign_ID         VARCHAR(20)   NOT NULL,
    Campaign_Name       VARCHAR(50)   NOT NULL,
    Test_Group          VARCHAR(10)   NOT NULL,
    Sent_Date           DATE          NOT NULL,
    Email_Opened        BIT           NOT NULL,
    Purchased_30D       INT           NOT NULL,
    Revenue_30D         DECIMAL(12,2) NOT NULL
);
