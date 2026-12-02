# %% [markdown]
# # 01 · Bronze ➜ Silver (PySpark, runs in Microsoft Fabric)
#
# **Goal:** take the raw files the Pipeline dropped into `Files/bronze/` and turn them into
# clean, typed **Delta tables** in the Lakehouse (the *Silver* layer).
#
# **Before running:**
# 1. Attach this notebook to the Lakehouse `Retail_Lakehouse` (left panel ➜ *Add lakehouse*).
# 2. Make sure these files exist in `Files/bronze/`:
#    `sales_transactions.csv`, `customers.csv`, `products.xlsx`, `stores.xlsx`, `campaign_ab_test.csv`
#
# **What you will learn:** reading CSV/Excel in Spark, removing duplicates, fixing mixed date
# formats, standardising text, handling nulls and bad values, data-quality logging,
# writing Delta tables, building a Date dimension.

# %%
from pyspark.sql import functions as F
from pyspark.sql import types as T
import pandas as pd

BRONZE = "Files/bronze"
dq_log = []  # data-quality log: (table, check, rows_affected)

def log(table, check, n):
    dq_log.append((table, check, int(n)))
    print(f"[{table}] {check}: {n:,}")

# %% [markdown]
# ## 1. Sales transactions
# Read everything as **string** first. Never trust raw types - if Spark guesses wrong you silently lose data.

# %%
sales_raw = (spark.read
             .option("header", True)
             .option("inferSchema", False)
             .csv(f"{BRONZE}/sales_transactions.csv"))
print("raw rows:", sales_raw.count())
sales_raw.show(5, truncate=False)

# %%
# 1a. Exact duplicate rows (POS system double-loaded some records)
before = sales_raw.count()
sales = sales_raw.dropDuplicates()
log("sales", "exact duplicates removed", before - sales.count())

# 1b. Mixed date formats: 'YYYY-MM-DD' and 'DD/MM/YYYY'
d = F.col("Order_Date")
sales = sales.withColumn(
    "Order_Date",
    F.when(d.rlike(r"^\d{4}-\d{2}-\d{2}$"), F.to_date(d, "yyyy-MM-dd"))
     .when(d.rlike(r"^\d{2}/\d{2}/\d{4}$"), F.to_date(d, "dd/MM/yyyy"))
)
log("sales", "rows with DD/MM/YYYY date fixed",
    sales_raw.filter(F.col("Order_Date").rlike(r"^\d{2}/\d{2}/\d{4}$")).count())
log("sales", "unparseable dates (should be 0)", sales.filter(F.col("Order_Date").isNull()).count())

# 1c. Payment method: ' upi', 'CREDIT CARD ', 'credit card' -> one standard spelling
pm_map = {"UPI": "UPI", "CREDIT CARD": "Credit Card", "DEBIT CARD": "Debit Card",
          "CASH": "Cash", "NET BANKING": "Net Banking", "WALLET": "Wallet"}
pm_key = F.upper(F.trim(F.col("Payment_Method")))
pm_expr = F.lit("Other")
for k, v in pm_map.items():
    pm_expr = F.when(pm_key == k, v).otherwise(pm_expr)
sales = sales.withColumn("Payment_Method", pm_expr)

# 1d. Cast numeric columns
sales = (sales
         .withColumn("Line_No", F.col("Line_No").cast("int"))
         .withColumn("Quantity", F.col("Quantity").cast("double").cast("int"))
         .withColumn("Unit_Price", F.col("Unit_Price").cast("decimal(12,2)"))
         .withColumn("Discount_Pct", F.col("Discount_Pct").cast("decimal(5,2)")))

# 1e. Missing discount -> 0 (business rule: no discount recorded = no discount given)
log("sales", "null discount set to 0", sales.filter(F.col("Discount_Pct").isNull()).count())
sales = sales.fillna({"Discount_Pct": 0})

# 1f. Negative quantity = sign typo at the till -> take absolute value, keep a flag
log("sales", "negative quantity fixed (abs)", sales.filter(F.col("Quantity") < 0).count())
sales = (sales
         .withColumn("Is_Qty_Corrected", F.col("Quantity") < 0)
         .withColumn("Quantity", F.abs("Quantity")))

# 1g. Missing quantity -> cannot compute revenue -> remove (and log it!)
log("sales", "rows dropped - null quantity", sales.filter(F.col("Quantity").isNull()).count())
sales = sales.filter(F.col("Quantity").isNotNull())

# 1h. Derived measures (line level)
sales = (sales
         .withColumn("Gross_Amount", F.round(F.col("Quantity") * F.col("Unit_Price"), 2))
         .withColumn("Discount_Amount", F.round(F.col("Gross_Amount") * F.col("Discount_Pct") / 100, 2))
         .withColumn("Net_Amount", F.round(F.col("Gross_Amount") - F.col("Discount_Amount"), 2))
         .withColumn("Is_Fulfilled", F.col("Order_Status") == "Completed"))

# 1i. Business-key uniqueness check: one row per (Order_ID, Line_No)
dupe_keys = sales.groupBy("Order_ID", "Line_No").count().filter("count > 1").count()
log("sales", "duplicate business keys after cleaning (should be 0)", dupe_keys)

sales.printSchema()

# %% [markdown]
# ## 2. Customers  (source: CRM SQL database export)

# %%
cust_raw = spark.read.option("header", True).csv(f"{BRONZE}/customers.csv")
print("raw rows:", cust_raw.count())

city_clean = F.initcap(F.trim(F.col("City")))
customers = (cust_raw
    .withColumn("City", F.when(city_clean == "Bangalore", "Bengaluru").otherwise(city_clean))
    .withColumn("First_Name", F.initcap(F.trim("First_Name")))
    .withColumn("Last_Name", F.initcap(F.trim("Last_Name")))
    .withColumn("Email", F.lower(F.trim("Email")))
    .withColumn("Age", F.col("Age").cast("double").cast("int"))
    .withColumn("Signup_Date", F.to_date("Signup_Date", "yyyy-MM-dd")))

log("customers", "invalid age (<18 or >100) set to null",
    customers.filter((F.col("Age") < 18) | (F.col("Age") > 100)).count())
customers = customers.withColumn(
    "Age", F.when(F.col("Age").between(18, 100), F.col("Age")))

# Duplicates differ only by name casing, so dedupe AFTER standardising, on the business key
before = customers.count()
customers = customers.dropDuplicates(["Customer_ID"])
log("customers", "duplicate customers removed", before - customers.count())

customers = (customers
    .withColumn("Full_Name", F.concat_ws(" ", "First_Name", "Last_Name"))
    .withColumn("Age_Group",
        F.when(F.col("Age").isNull(), "Unknown")
         .when(F.col("Age") < 25, "18-24")
         .when(F.col("Age") < 35, "25-34")
         .when(F.col("Age") < 45, "35-44")
         .when(F.col("Age") < 55, "45-54")
         .otherwise("55+")))
customers.groupBy("City").count().orderBy("City").show()

# %% [markdown]
# ## 3. Products & Stores (Excel files)
# Spark cannot read `.xlsx` directly, so we read with **pandas** via the Lakehouse's local mount path
# and convert to a Spark DataFrame. (Alternative: use a **Dataflow Gen2** to load Excel - try both!)

# %%
LOCAL = "/lakehouse/default/Files/bronze"
products_pd = pd.read_excel(f"{LOCAL}/products.xlsx", sheet_name="Products")
stores_pd = pd.read_excel(f"{LOCAL}/stores.xlsx", sheet_name="Stores")

stores_pd["Store_Type"] = stores_pd["Store_Type"].fillna("Unknown")
log("stores", "missing Store_Type filled with 'Unknown'", (stores_pd["Store_Type"] == "Unknown").sum())

products = (spark.createDataFrame(products_pd.astype({"Launch_Date": str}))
            .withColumn("Unit_Cost", F.col("Unit_Cost").cast("decimal(12,2)"))
            .withColumn("List_Price", F.col("List_Price").cast("decimal(12,2)"))
            .withColumn("Launch_Date", F.to_date("Launch_Date"))
            .withColumn("Price_Band",
                F.when(F.col("List_Price") < 500, "Budget (<500)")
                 .when(F.col("List_Price") < 2000, "Mid (500-2K)")
                 .when(F.col("List_Price") < 10000, "Premium (2K-10K)")
                 .otherwise("Luxury (10K+)")))
stores = (spark.createDataFrame(stores_pd.astype({"Open_Date": str}))
          .withColumn("Open_Date", F.to_date("Open_Date")))

# %% [markdown]
# ## 4. Campaign A/B test

# %%
campaign = (spark.read.option("header", True).csv(f"{BRONZE}/campaign_ab_test.csv")
    .withColumn("Sent_Date", F.to_date("Sent_Date"))
    .withColumn("Email_Opened", F.col("Email_Opened").cast("boolean"))
    .withColumn("Purchased_30D", F.col("Purchased_30D").cast("int"))
    .withColumn("Revenue_30D", F.col("Revenue_30D").cast("decimal(12,2)")))

# %% [markdown]
# ## 5. Referential integrity checks
# Every sale should point to a real customer, product and store. Orphans = broken joins in Power BI.

# %%
log("sales", "orphan Customer_ID", sales.join(customers, "Customer_ID", "left_anti").count())
log("sales", "orphan Product_ID", sales.join(products, "Product_ID", "left_anti").count())
log("sales", "orphan Store_ID", sales.join(stores, "Store_ID", "left_anti").count())

# %% [markdown]
# ## 6. Date dimension
# Every BI model needs a proper calendar table (for YTD, MoM, YoY in DAX).
# Indian financial year runs April-March, so we add FY columns too.

# %%
dim_date = (spark.sql("SELECT explode(sequence(to_date('2023-01-01'), to_date('2026-12-31'), interval 1 day)) AS Date")
    .withColumn("Date_Key", F.date_format("Date", "yyyyMMdd").cast("int"))
    .withColumn("Year", F.year("Date"))
    .withColumn("Quarter", F.concat(F.lit("Q"), F.quarter("Date")))
    .withColumn("Month_No", F.month("Date"))
    .withColumn("Month_Name", F.date_format("Date", "MMM"))
    .withColumn("Year_Month", F.date_format("Date", "yyyy-MM"))
    .withColumn("Day_Of_Week_No", F.dayofweek("Date"))
    .withColumn("Day_Name", F.date_format("Date", "EEE"))
    .withColumn("Is_Weekend", F.dayofweek("Date").isin(1, 7))
    .withColumn("FY_Year", F.when(F.month("Date") >= 4, F.year("Date") + 1).otherwise(F.year("Date")))
    .withColumn("Fiscal_Year", F.concat(F.lit("FY"), (F.col("FY_Year") % 100).cast("string")))
    .withColumn("Is_Festive_Season", F.month("Date").isin(10, 11, 12)))

# %% [markdown]
# ## 7. Write Silver Delta tables

# %%
def save(df, name):
    df.write.mode("overwrite").format("delta").option("overwriteSchema", "true").saveAsTable(name)
    print(f"saved {name}: {spark.table(name).count():,} rows")

save(sales, "silver_sales")
save(customers, "silver_customers")
save(products, "silver_products")
save(stores, "silver_stores")
save(campaign, "silver_campaign")
save(dim_date, "silver_dim_date")

dq = spark.createDataFrame(dq_log, "Table_Name string, Check_Name string, Rows_Affected int") \
          .withColumn("Run_Timestamp", F.current_timestamp())
dq.write.mode("append").format("delta").saveAsTable("dq_log")
dq.show(truncate=False)
