"""
local_pipeline.py
-----------------
Runs the WHOLE Bronze -> Silver -> Gold pipeline on your laptop, no Fabric needed.

  * Silver: same cleaning rules as notebooks/01_bronze_to_silver (written in pandas instead of PySpark)
  * Gold:   executes the REAL sql/01..04 files using DuckDB (a small local SQL engine).
            A few T-SQL-only bits are auto-translated (see translate_tsql below).
  * Output: data/silver/*.csv and data/gold/*.csv
            -> you can load data/gold/*.csv straight into Power BI Desktop to practise
               if you don't have a Fabric workspace yet.

Run:  python scripts/local_pipeline.py
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd
import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW, SILVER, GOLD, SQL = (ROOT / "data" / "raw", ROOT / "data" / "silver",
                          ROOT / "data" / "gold", ROOT / "sql")
SILVER.mkdir(parents=True, exist_ok=True)
GOLD.mkdir(parents=True, exist_ok=True)

dq_log = []
def log(table, check, n):
    dq_log.append((table, check, int(n)))
    print(f"  [{table}] {check}: {n:,}")

# ============================================================================
# SILVER (mirror of notebooks/01_bronze_to_silver.py)
# ============================================================================
print("SILVER")
sales_raw = pd.read_csv(RAW / "sales_transactions.csv", dtype=str)
sales = sales_raw.drop_duplicates().copy()
log("sales", "exact duplicates removed", len(sales_raw) - len(sales))

d = sales["Order_Date"]
iso = d.str.match(r"^\d{4}-\d{2}-\d{2}$")
dmy = d.str.match(r"^\d{2}/\d{2}/\d{4}$")
sales["Order_Date"] = pd.NaT
sales.loc[iso, "Order_Date"] = pd.to_datetime(d[iso], format="%Y-%m-%d")
sales.loc[dmy, "Order_Date"] = pd.to_datetime(d[dmy], format="%d/%m/%Y")
sales["Order_Date"] = pd.to_datetime(sales["Order_Date"]).dt.date
log("sales", "rows with DD/MM/YYYY date fixed", dmy.sum())
log("sales", "unparseable dates (should be 0)", sales["Order_Date"].isna().sum())

pm_map = {"UPI": "UPI", "CREDIT CARD": "Credit Card", "DEBIT CARD": "Debit Card",
          "CASH": "Cash", "NET BANKING": "Net Banking", "WALLET": "Wallet"}
sales["Payment_Method"] = sales["Payment_Method"].str.strip().str.upper().map(pm_map).fillna("Other")

sales["Line_No"] = sales["Line_No"].astype(int)
sales["Quantity"] = pd.to_numeric(sales["Quantity"]).astype("Int64")
sales["Unit_Price"] = pd.to_numeric(sales["Unit_Price"])
sales["Discount_Pct"] = pd.to_numeric(sales["Discount_Pct"])

log("sales", "null discount set to 0", sales["Discount_Pct"].isna().sum())
sales["Discount_Pct"] = sales["Discount_Pct"].fillna(0)

neg = sales["Quantity"] < 0
log("sales", "negative quantity fixed (abs)", neg.sum())
sales["Is_Qty_Corrected"] = neg.fillna(False).astype(bool)
sales["Quantity"] = sales["Quantity"].abs()

log("sales", "rows dropped - null quantity", sales["Quantity"].isna().sum())
sales = sales[sales["Quantity"].notna()].copy()
sales["Quantity"] = sales["Quantity"].astype(int)

sales["Gross_Amount"] = (sales["Quantity"] * sales["Unit_Price"]).round(2)
sales["Discount_Amount"] = (sales["Gross_Amount"] * sales["Discount_Pct"] / 100).round(2)
sales["Net_Amount"] = (sales["Gross_Amount"] - sales["Discount_Amount"]).round(2)
sales["Is_Fulfilled"] = sales["Order_Status"] == "Completed"
log("sales", "duplicate business keys after cleaning (should be 0)",
    sales.duplicated(["Order_ID", "Line_No"]).sum())

cust = pd.read_csv(RAW / "customers.csv", dtype=str)
city = cust["City"].str.strip().str.title()
cust["City"] = city.replace({"Bangalore": "Bengaluru"})
cust["First_Name"] = cust["First_Name"].str.strip().str.title()
cust["Last_Name"] = cust["Last_Name"].str.strip().str.title()
cust["Email"] = cust["Email"].str.strip().str.lower()
cust["Age"] = pd.to_numeric(cust["Age"]).astype("Int64")
cust["Signup_Date"] = pd.to_datetime(cust["Signup_Date"]).dt.date
bad_age = (cust["Age"] < 18) | (cust["Age"] > 100)
log("customers", "invalid age (<18 or >100) set to null", bad_age.fillna(False).sum())
cust.loc[bad_age.fillna(False), "Age"] = pd.NA
before = len(cust)
cust = cust.drop_duplicates("Customer_ID").copy()
log("customers", "duplicate customers removed", before - len(cust))
cust["Full_Name"] = cust["First_Name"] + " " + cust["Last_Name"]
age = cust["Age"].astype(float).to_numpy()
cust["Age_Group"] = np.select(
    [np.isnan(age), age < 25, age < 35, age < 45, age < 55],
    ["Unknown", "18-24", "25-34", "35-44", "45-54"], default="55+")

products = pd.read_excel(RAW / "products.xlsx", sheet_name="Products")
products["Launch_Date"] = pd.to_datetime(products["Launch_Date"]).dt.date
products["Price_Band"] = pd.cut(products["List_Price"], [-1, 499.99, 1999.99, 9999.99, 1e12],
                                labels=["Budget (<500)", "Mid (500-2K)", "Premium (2K-10K)", "Luxury (10K+)"]).astype(str)
stores = pd.read_excel(RAW / "stores.xlsx", sheet_name="Stores")
log("stores", "missing Store_Type filled with 'Unknown'", stores["Store_Type"].isna().sum())
stores["Store_Type"] = stores["Store_Type"].fillna("Unknown")
stores["Open_Date"] = pd.to_datetime(stores["Open_Date"]).dt.date

campaign = pd.read_csv(RAW / "campaign_ab_test.csv")

log("sales", "orphan Customer_ID", (~sales["Customer_ID"].isin(cust["Customer_ID"])).sum())
log("sales", "orphan Product_ID", (~sales["Product_ID"].isin(products["Product_ID"])).sum())
log("sales", "orphan Store_ID", (~sales["Store_ID"].isin(stores["Store_ID"])).sum())

dates = pd.date_range("2023-01-01", "2026-12-31", freq="D")
dim_date = pd.DataFrame({"Date": dates.date})
dim_date["Date_Key"] = dates.strftime("%Y%m%d").astype(int)
dim_date["Year"] = dates.year
dim_date["Quarter"] = "Q" + dates.quarter.astype(str)
dim_date["Month_No"] = dates.month
dim_date["Month_Name"] = dates.strftime("%b")
dim_date["Year_Month"] = dates.strftime("%Y-%m")
dim_date["Day_Of_Week_No"] = (dates.day_of_week + 1) % 7 + 1   # Spark: Sunday=1 ... Saturday=7
dim_date["Day_Name"] = dates.strftime("%a")
dim_date["Is_Weekend"] = dim_date["Day_Of_Week_No"].isin([1, 7])
fy = np.where(dates.month >= 4, dates.year + 1, dates.year)
dim_date["Fiscal_Year"] = "FY" + pd.Series(fy % 100).astype(str).str.zfill(2)
dim_date["Is_Festive_Season"] = dates.month.isin([10, 11, 12])

silver = {"silver_sales": sales, "silver_customers": cust, "silver_products": products,
          "silver_stores": stores, "silver_campaign": campaign, "silver_dim_date": dim_date}
for name, df in silver.items():
    df.to_csv(SILVER / f"{name}.csv", index=False)
pd.DataFrame(dq_log, columns=["Table_Name", "Check_Name", "Rows_Affected"]).to_csv(SILVER / "dq_log.csv", index=False)

# ============================================================================
# GOLD - run the real SQL files with DuckDB
# ============================================================================
def translate_tsql(sql: str) -> str:
    """Tiny T-SQL -> DuckDB translation, only for local testing."""
    sql = sql.replace("Retail_Lakehouse.dbo.", "")
    sql = re.sub(r"\[(\w+)\]", r'"\1"', sql)                       # [Year] -> "Year"
    sql = re.sub(r"\bBIT\b", "BOOLEAN", sql)
    sql = sql.replace("CREATE OR ALTER VIEW", "CREATE OR REPLACE VIEW")
    sql = re.sub(r"DATEDIFF\((\w+),", r"datediff('\1',", sql)
    return sql


def run_sql_file(con, path, show=False):
    text = translate_tsql(path.read_text())
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    batches = re.split(r"^\s*GO\s*$", text, flags=re.M)
    results = []
    for batch in batches:
        for stmt in batch.split(";"):
            body = "\n".join(l for l in stmt.splitlines() if not l.strip().startswith("--")).strip()
            if not body:
                continue
            res = con.execute(body)
            if body.upper().startswith(("SELECT", "WITH")):
                results.append(res.df())
    return results


print("\nGOLD (running sql/*.sql in DuckDB)")
con = duckdb.connect()
con.execute("SET integer_division = true")   # T-SQL: INT / INT = INT
con.execute("CREATE SCHEMA dbo")
for name in silver:
    con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_csv_auto('{(SILVER / (name + '.csv')).as_posix()}')")

run_sql_file(con, SQL / "01_create_gold_tables.sql")
recon = run_sql_file(con, SQL / "02_load_gold.sql")[-1]
print("  Reconciliation (silver vs gold):")
print(recon.to_string(index=False))
run_sql_file(con, SQL / "03_views.sql")
answers = run_sql_file(con, SQL / "04_business_questions.sql")
print(f"  04_business_questions.sql: {len(answers)} queries ran OK")

for t in ["dim_date", "dim_customer", "dim_product", "dim_store", "fact_sales", "fact_campaign"]:
    con.execute(f"COPY dbo.{t} TO '{(GOLD / (t + '.csv')).as_posix()}' (HEADER)")
    n = con.execute(f"SELECT COUNT(*) FROM dbo.{t}").fetchone()[0]
    print(f"  gold/{t}.csv: {n:,} rows")
for v in ["vw_monthly_kpis", "vw_store_yearly", "vw_product_pareto", "vw_cohort_retention"]:
    con.execute(f"COPY (SELECT * FROM dbo.{v}) TO '{(GOLD / (v + '.csv')).as_posix()}' (HEADER)")

# save the answers to the 10 business questions so you can compare with your own
with open(GOLD / "business_questions_answers.txt", "w", encoding="utf-8") as fh:
    for i, df in enumerate(answers, 1):
        fh.write(f"===== Q{i} =====\n{df.to_string(index=False)}\n\n")
print("\nDone.")
