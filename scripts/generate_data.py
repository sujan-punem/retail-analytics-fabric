"""
generate_data.py
----------------
Creates the RAW (Bronze) source files for the Retail Analytics project.

The company: "UrbanCart Retail" - 11 physical stores across India + 1 online store.
Period: Jan 2023 - Dec 2025 (3 full years, so we can do YoY comparisons).

The data is synthetic but realistic, and it hides several "business stories"
that you should DISCOVER during analysis (don't peek if you want the challenge!):
  * Festive-season spikes (Oct/Nov - Diwali, Dec - year end)
  * Overall growth in 2024, slower growth in 2025
  * One store collapses in 2025 (a new competitor opened nearby)
  * ~30% of customers churn (stop buying) at some point
  * A marketing campaign A/B test in Sept 2025 with a real (small) lift

It also deliberately includes DIRTY DATA that you must clean in the Silver layer:
  * exact duplicate rows
  * mixed date formats (YYYY-MM-DD and DD/MM/YYYY)
  * inconsistent text casing / extra spaces (cities, payment methods)
  * missing values (quantity, discount, age, email)
  * impossible values (negative quantity, age 150)

Output files (data/raw):
  sales_transactions.csv   -> lands in Lakehouse via Pipeline (Copy activity)
  customers.csv            -> pretend this comes from a SQL database (CRM)
  products.xlsx            -> Excel file maintained by the merchandising team
  stores.xlsx              -> Excel file maintained by operations
  campaign_ab_test.csv     -> export from the marketing tool

Run:  python scripts/generate_data.py
"""

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

START = pd.Timestamp("2023-01-01")
END = pd.Timestamp("2025-12-31")
N_CUSTOMERS = 5000

# ----------------------------------------------------------------------------
# 1. STORES
# ----------------------------------------------------------------------------
stores = pd.DataFrame(
    [
        ("S000", "UrbanCart Online", "Online", "Online", "Online", "Online", "2021-01-01"),
        ("S001", "UrbanCart Connaught Place", "New Delhi", "Delhi", "North", "High Street", "2019-04-01"),
        ("S002", "UrbanCart Gurugram Mall", "Gurugram", "Haryana", "North", "Mall", "2020-02-15"),
        ("S003", "UrbanCart Jaipur", "Jaipur", "Rajasthan", "North", "Mall", "2021-06-10"),
        ("S004", "UrbanCart Bandra", "Mumbai", "Maharashtra", "West", "High Street", "2018-11-01"),
        ("S005", "UrbanCart Pune", "Pune", "Maharashtra", "West", "Mall", "2020-08-20"),
        ("S006", "UrbanCart Ahmedabad", "Ahmedabad", "Gujarat", "West", "Outlet", "2022-01-05"),
        ("S007", "UrbanCart T Nagar", "Chennai", "Tamil Nadu", "South", "High Street", "2019-07-12"),
        ("S008", "UrbanCart Koramangala", "Bengaluru", "Karnataka", "South", "Mall", "2019-03-03"),
        ("S009", "UrbanCart Hyderabad", "Hyderabad", "Telangana", "South", "Mall", "2021-09-09"),
        ("S010", "UrbanCart Park Street", "Kolkata", "West Bengal", "East", "High Street", "2020-12-01"),
        ("S011", "UrbanCart Bhubaneswar", "Bhubaneswar", "Odisha", "East", "Outlet", "2022-10-15"),
    ],
    columns=["Store_ID", "Store_Name", "City", "State", "Region", "Store_Type", "Open_Date"],
)
# fake manager emails - used later for Row-Level Security in Power BI
stores["Manager_Email"] = [
    "online.manager@urbancart.example"
] + [f"manager.{s.lower()}@urbancart.example" for s in stores["Store_ID"][1:]]
# store "size" drives how much traffic each store gets
store_weight = np.array([0, 1.3, 1.1, 0.7, 1.4, 1.0, 0.6, 1.0, 1.3, 0.9, 0.9, 0.5])

# ----------------------------------------------------------------------------
# 2. PRODUCTS
# ----------------------------------------------------------------------------
catalog = {
    "Electronics": {
        "sub": ["Mobiles", "Headphones", "Smartwatches", "Chargers & Cables", "Speakers"],
        "brands": ["Voltix", "Sonara", "Pixelon", "Ampere"],
        "price": (499, 45000),
        "margin": (0.10, 0.25),
    },
    "Clothing": {
        "sub": ["Men Shirts", "Women Kurtas", "Jeans", "T-Shirts", "Jackets"],
        "brands": ["Threadline", "Urbana", "Kosha", "Denimco"],
        "price": (399, 4999),
        "margin": (0.35, 0.55),
    },
    "Home & Kitchen": {
        "sub": ["Cookware", "Bedsheets", "Storage", "Appliances", "Decor"],
        "brands": ["HomeNest", "Kitchora", "Cozyline"],
        "price": (299, 12000),
        "margin": (0.25, 0.40),
    },
    "Beauty": {
        "sub": ["Skincare", "Haircare", "Fragrance", "Makeup"],
        "brands": ["Glowveda", "Lumina", "Aurel"],
        "price": (149, 3499),
        "margin": (0.40, 0.60),
    },
    "Sports": {
        "sub": ["Fitness Equipment", "Sportswear", "Footwear", "Outdoor"],
        "brands": ["Stridex", "Peakfit", "Trekko"],
        "price": (299, 15000),
        "margin": (0.25, 0.40),
    },
    "Groceries": {
        "sub": ["Staples", "Snacks", "Beverages", "Dry Fruits"],
        "brands": ["FarmFresh", "Annapurna Foods", "Sippy"],
        "price": (49, 1499),
        "margin": (0.08, 0.18),
    },
}
cat_popularity = {"Electronics": 0.14, "Clothing": 0.24, "Home & Kitchen": 0.15,
                  "Beauty": 0.14, "Sports": 0.09, "Groceries": 0.24}

rows = []
pid = 1
for cat, c in catalog.items():
    n = 24 if cat in ("Clothing", "Groceries") else 18
    for _ in range(n):
        sub = rng.choice(c["sub"])
        brand = rng.choice(c["brands"])
        lo, hi = c["price"]
        # log-uniform prices look more natural than uniform
        price = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
        price = round(price / 10) * 10 - 1  # e.g. 1299, 499
        price = max(price, lo)
        margin = rng.uniform(*c["margin"])
        cost = round(price * (1 - margin), 2)
        name = f"{brand} {sub} {rng.choice(['Classic','Pro','Lite','Max','Plus','Essential','Prime'])} {pid:03d}"
        rows.append((f"P{pid:04d}", name, cat, sub, brand, cost, price, "2022-01-01"))
        pid += 1
products = pd.DataFrame(rows, columns=["Product_ID", "Product_Name", "Category", "Sub_Category",
                                       "Brand", "Unit_Cost", "List_Price", "Launch_Date"])
# a few products have a popularity boost (best sellers -> Pareto 80/20 story)
prod_weight = np.clip(rng.pareto(1.6, len(products)) + 0.2, None, 5)
prod_weight *= products["Category"].map(cat_popularity).values
# cheaper items sell in much higher volume than expensive ones
prod_weight *= products["List_Price"].values ** -0.75
prod_weight /= prod_weight.sum()

# ----------------------------------------------------------------------------
# 3. CUSTOMERS
# ----------------------------------------------------------------------------
first = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Krishna", "Ishaan", "Rohan",
         "Ananya", "Diya", "Aadhya", "Saanvi", "Pari", "Anika", "Navya", "Meera", "Kavya", "Priya",
         "Rahul", "Karthik", "Nikhil", "Sneha", "Pooja", "Divya", "Lakshmi", "Farhan", "Zoya", "Imran",
         "Harpreet", "Gurpreet", "Neha", "Siddharth", "Varun", "Tanvi", "Riya", "Manish", "Deepak", "Asha"]
last = ["Sharma", "Verma", "Reddy", "Iyer", "Nair", "Patel", "Shah", "Gupta", "Singh", "Kumar",
        "Das", "Banerjee", "Mukherjee", "Rao", "Naidu", "Joshi", "Kulkarni", "Desai", "Khan", "Fernandes",
        "Menon", "Pillai", "Chopra", "Malhotra", "Agarwal", "Mishra", "Pandey", "Bose", "Sen", "Ghosh"]

phys = stores[stores["Store_ID"] != "S000"].reset_index(drop=True)
home_idx = rng.choice(len(phys), N_CUSTOMERS, p=store_weight[1:] / store_weight[1:].sum())

cust = pd.DataFrame({
    "Customer_ID": [f"C{i:05d}" for i in range(1, N_CUSTOMERS + 1)],
    "First_Name": rng.choice(first, N_CUSTOMERS),
    "Last_Name": rng.choice(last, N_CUSTOMERS),
    "Gender": rng.choice(["Male", "Female", "Other"], N_CUSTOMERS, p=[0.49, 0.49, 0.02]),
    "Age": np.clip(rng.normal(34, 10, N_CUSTOMERS).round(), 18, 75).astype(int),
    "City": phys.loc[home_idx, "City"].values,
    "State": phys.loc[home_idx, "State"].values,
    "Home_Store_ID": phys.loc[home_idx, "Store_ID"].values,
})
# signup dates: some existed before 2023, others join over time
signup_offset = rng.integers(-700, 1000, N_CUSTOMERS)
cust["Signup_Date"] = pd.Series(START + pd.to_timedelta(signup_offset, unit="D")).clip(upper=END - pd.Timedelta(days=60))
cust["Email"] = (cust["First_Name"].str.lower() + "." + cust["Last_Name"].str.lower()
                 + cust.index.astype(str) + "@mail.example")
cust["Loyalty_Tier"] = rng.choice(["Bronze", "Silver", "Gold", "Platinum"], N_CUSTOMERS, p=[0.5, 0.3, 0.15, 0.05])

# hidden behaviour (NOT exported): purchase rate, online preference, churn date
tier_boost = cust["Loyalty_Tier"].map({"Bronze": 0.8, "Silver": 1.0, "Gold": 1.4, "Platinum": 2.0}).values
rate = rng.gamma(1.4, 0.38, N_CUSTOMERS) * tier_boost  # orders per month
online_pref = np.clip(rng.beta(2, 3.5, N_CUSTOMERS) + (35 - cust["Age"].values) * 0.006, 0.02, 0.95)
churns = rng.random(N_CUSTOMERS) < 0.30
churn_date = cust["Signup_Date"] + pd.to_timedelta(rng.integers(120, 900, N_CUSTOMERS), unit="D")
churn_date = churn_date.where(churns, pd.Timestamp("2099-01-01"))

# ----------------------------------------------------------------------------
# 4. SALES TRANSACTIONS
# ----------------------------------------------------------------------------
months = pd.date_range(START, END, freq="MS")
season = {1: 0.85, 2: 0.80, 3: 0.95, 4: 0.90, 5: 0.95, 6: 0.90,
          7: 0.85, 8: 1.00, 9: 1.05, 10: 1.45, 11: 1.55, 12: 1.30}
year_growth = {2023: 1.00, 2024: 1.14, 2025: 1.19}

orders = []
for i in range(N_CUSTOMERS):
    s_date, c_date = cust.at[i, "Signup_Date"], churn_date[i]
    for m in months:
        if m + pd.offsets.MonthEnd(0) < s_date or m > c_date:
            continue
        lam = rate[i] * season[m.month] * year_growth[m.year]
        # churning customers slow down in the 3 months before leaving
        if (c_date - m).days < 90:
            lam *= 0.5
        k = rng.poisson(lam)
        for _ in range(k):
            d = m + pd.Timedelta(days=int(rng.integers(0, m.days_in_month)))
            if d < s_date or d > c_date or d > END:
                continue
            online = rng.random() < online_pref[i]
            if online:
                store = "S000"
            else:
                # 85% at home store, 15% at a random other store (travel)
                store = cust.at[i, "Home_Store_ID"] if rng.random() < 0.85 else rng.choice(phys["Store_ID"])
                # STORY: Chennai T Nagar (S007) - competitor opens Feb 2025, footfall drops sharply
                if store == "S007" and d >= pd.Timestamp("2025-02-01") and rng.random() < 0.55:
                    continue
            orders.append((i, d, store, "Online" if online else "In-Store"))

orders = pd.DataFrame(orders, columns=["cust_idx", "Order_Date", "Store_ID", "Channel"])
orders = orders.sort_values("Order_Date").reset_index(drop=True)
orders["Order_ID"] = [f"ORD{n:07d}" for n in range(1, len(orders) + 1)]
orders["Customer_ID"] = cust["Customer_ID"].values[orders["cust_idx"]]

n_lines = rng.choice([1, 2, 3, 4], len(orders), p=[0.45, 0.30, 0.17, 0.08])
lines = orders.loc[orders.index.repeat(n_lines)].reset_index(drop=True)
lines["Line_No"] = lines.groupby("Order_ID").cumcount() + 1

pidx = rng.choice(len(products), len(lines), p=prod_weight)
lines["Product_ID"] = products["Product_ID"].values[pidx]
price = products["List_Price"].values[pidx]
cheap = price < 1000
lines["Quantity"] = np.where(cheap, rng.choice([1, 2, 3, 4, 5], len(lines), p=[0.45, 0.25, 0.15, 0.1, 0.05]),
                             rng.choice([1, 2], len(lines), p=[0.9, 0.1]))
festive = lines["Order_Date"].dt.month.isin([10, 11, 12]).values
disc_choices = np.array([0, 5, 10, 15, 20, 30])
lines["Discount_Pct"] = np.where(
    festive,
    rng.choice(disc_choices, len(lines), p=[0.25, 0.15, 0.25, 0.15, 0.12, 0.08]),
    rng.choice(disc_choices, len(lines), p=[0.55, 0.15, 0.18, 0.07, 0.04, 0.01]),
).astype(float)
lines["Unit_Price"] = price.astype(float)
lines["Payment_Method"] = rng.choice(["UPI", "Credit Card", "Debit Card", "Cash", "Net Banking", "Wallet"],
                                     len(lines), p=[0.42, 0.18, 0.14, 0.12, 0.06, 0.08])
# in-store can't be net banking; online can't be cash
lines.loc[(lines["Channel"] == "In-Store") & (lines["Payment_Method"] == "Net Banking"), "Payment_Method"] = "UPI"
lines.loc[(lines["Channel"] == "Online") & (lines["Payment_Method"] == "Cash"), "Payment_Method"] = "UPI"
# order status is per ORDER, not per line
status = rng.choice(["Completed", "Returned", "Cancelled"], len(orders), p=[0.92, 0.05, 0.03])
lines["Order_Status"] = pd.Series(status, index=orders["Order_ID"]).loc[lines["Order_ID"]].values

sales = lines[["Order_ID", "Line_No", "Order_Date", "Customer_ID", "Store_ID", "Channel", "Product_ID",
               "Quantity", "Unit_Price", "Discount_Pct", "Payment_Method", "Order_Status"]].copy()

# ----------------------------------------------------------------------------
# 5. CAMPAIGN A/B TEST  (Sept 2025 "Festive Early Access" email + coupon)
# ----------------------------------------------------------------------------
recent = sales[(sales["Order_Date"] >= "2025-03-01") & (sales["Order_Date"] < "2025-09-01")]["Customer_ID"].unique()
ab_ids = rng.choice(recent, size=min(4000, len(recent)), replace=False)
group = rng.choice(["Control", "Treatment"], len(ab_ids))
conv_p = np.where(group == "Treatment", 0.235, 0.20)
converted = rng.random(len(ab_ids)) < conv_p
rev = np.where(converted, np.round(rng.lognormal(7.6, 0.8, len(ab_ids)) * np.where(group == "Treatment", 1.03, 1.0), 2), 0.0)
campaign = pd.DataFrame({
    "Customer_ID": ab_ids,
    "Campaign_ID": "CMP-2025-09-FEA",
    "Campaign_Name": "Festive Early Access",
    "Test_Group": group,
    "Sent_Date": "2025-09-05",
    "Email_Opened": np.where(group == "Treatment", rng.random(len(ab_ids)) < 0.42, False),
    "Purchased_30D": converted.astype(int),
    "Revenue_30D": rev,
})

# ----------------------------------------------------------------------------
# 6. MAKE IT DIRTY (real data is never clean!)
# ----------------------------------------------------------------------------
def dirty_sales(df):
    df = df.copy()
    n = len(df)
    # mixed date formats: 15% written as DD/MM/YYYY
    d = df["Order_Date"].dt.strftime("%Y-%m-%d")
    alt = rng.random(n) < 0.15
    d[alt] = df.loc[alt, "Order_Date"].dt.strftime("%d/%m/%Y")
    df["Order_Date"] = d
    # payment method: messy casing / spaces
    pm = df["Payment_Method"].astype(object)
    m1 = rng.random(n) < 0.06
    pm[m1] = pm[m1].str.lower()
    m2 = rng.random(n) < 0.04
    pm[m2] = pm[m2].str.upper() + " "
    df["Payment_Method"] = pm
    # missing quantity / discount
    q = df["Quantity"].astype("Int64")
    q[rng.random(n) < 0.004] = pd.NA
    neg = rng.random(n) < 0.002
    q[neg] = -q[neg]
    df["Quantity"] = q
    df.loc[rng.random(n) < 0.01, "Discount_Pct"] = np.nan
    # exact duplicate rows (double-loaded from POS)
    dup = df.sample(frac=0.012, random_state=SEED)
    df = pd.concat([df, dup]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    return df


def dirty_customers(df):
    df = df.copy()
    n = len(df)
    df["Signup_Date"] = df["Signup_Date"].dt.strftime("%Y-%m-%d")
    city = df["City"].astype(object)
    m = rng.random(n) < 0.08
    city[m] = city[m].str.lower()
    m = rng.random(n) < 0.05
    city[m] = "  " + city[m] + " "
    df["City"] = city
    df.loc[df["City"].str.strip().str.lower() == "bengaluru", "City"] = np.where(
        rng.random((df["City"].str.strip().str.lower() == "bengaluru").sum()) < 0.3, "Bangalore", "Bengaluru")
    age = df["Age"].astype("Int64")
    age[rng.random(n) < 0.03] = pd.NA
    age[rng.random(n) < 0.004] = 150
    df["Age"] = age
    df.loc[rng.random(n) < 0.02, "Email"] = np.nan
    dup = df.sample(n=45, random_state=SEED).copy()
    dup["First_Name"] = dup["First_Name"].str.upper()
    df = pd.concat([df, dup]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    return df


sales_raw = dirty_sales(sales)
cust_raw = dirty_customers(cust.drop(columns=["Home_Store_ID"]))
stores_raw = stores.copy()
stores_raw.loc[stores_raw["Store_ID"] == "S011", "Store_Type"] = None  # missing value in Excel

# ----------------------------------------------------------------------------
# 7. WRITE FILES
# ----------------------------------------------------------------------------
sales_raw.to_csv(OUT / "sales_transactions.csv", index=False)
cust_raw.to_csv(OUT / "customers.csv", index=False)
campaign.to_csv(OUT / "campaign_ab_test.csv", index=False)
with pd.ExcelWriter(OUT / "products.xlsx") as xw:
    products.to_excel(xw, sheet_name="Products", index=False)
with pd.ExcelWriter(OUT / "stores.xlsx") as xw:
    stores_raw.to_excel(xw, sheet_name="Stores", index=False)

print("Rows written:")
print(f"  sales_transactions.csv : {len(sales_raw):,}  ({sales['Order_ID'].nunique():,} orders)")
print(f"  customers.csv          : {len(cust_raw):,}")
print(f"  products.xlsx          : {len(products):,}")
print(f"  stores.xlsx            : {len(stores_raw):,}")
print(f"  campaign_ab_test.csv   : {len(campaign):,}")
