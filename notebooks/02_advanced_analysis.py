# %% [markdown]
# # 02 · Advanced Analysis (Python / pandas)
#
# Runs **in Fabric** (attached to `Retail_Lakehouse`) **or locally** (reads `data/silver/*.csv`).
#
# | # | Analysis | Business question |
# |---|----------|-------------------|
# | 1 | KPIs & trend | How is the business doing? |
# | 2 | Store performance | Is any store in trouble? |
# | 3 | Pareto (80/20) | Which products really matter? |
# | 4 | RFM segmentation | Who are our best / at-risk customers? |
# | 5 | Cohort retention | Do new customers come back? |
# | 6 | Churn prediction | Who is likely to leave next? |
# | 7 | A/B test | Did the Sept-2025 campaign work? |
# | 8 | Forecast | What revenue should we expect next quarter? |
#
# Outputs written back for Power BI: `ml_customer_segments`, `ml_sales_forecast`, `ml_ab_test_summary`.

# %%
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, roc_curve, classification_report

try:
    spark  # defined automatically inside a Fabric notebook
    IN_FABRIC = True
except NameError:
    IN_FABRIC = False
    matplotlib.use("Agg")

if IN_FABRIC:
    IMG = Path("/lakehouse/default/Files/charts")
    load = lambda t: spark.read.table(t).toPandas()
else:
    ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd().parent
    IMG = ROOT / "docs" / "images"
    load = lambda t: pd.read_csv(ROOT / "data" / "silver" / f"{t}.csv")
IMG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"figure.figsize": (10, 4.5), "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.3})
BLUE, ORANGE, GREY, RED, GREEN = "#2a6fdb", "#f08c2e", "#9aa3ad", "#d64545", "#2e9e6a"

def save_fig(name):
    plt.tight_layout()
    plt.savefig(IMG / f"{name}.png", dpi=130)
    if IN_FABRIC:
        plt.show()
    plt.close()

results = {}  # key numbers, used to write the insights report

# %%
sales = load("silver_sales")
customers = load("silver_customers")
products = load("silver_products")
stores = load("silver_stores")
campaign = load("silver_campaign")

sales["Order_Date"] = pd.to_datetime(sales["Order_Date"])
customers["Signup_Date"] = pd.to_datetime(customers["Signup_Date"])
sales = sales.merge(products[["Product_ID", "Category", "Product_Name", "Unit_Cost"]], on="Product_ID")
sales["Cost_Amount"] = sales["Quantity"] * sales["Unit_Cost"]
sales["Profit_Amount"] = sales["Net_Amount"] - sales["Cost_Amount"]

# Revenue rule: only COMPLETED orders count (returns/cancellations are not revenue)
done = sales[sales["Order_Status"] == "Completed"].copy()
done["Year"] = done["Order_Date"].dt.year
done["Month"] = done["Order_Date"].dt.to_period("M")
print(f"{len(sales):,} lines, {len(done):,} completed lines, {done['Order_ID'].nunique():,} completed orders")

# %% [markdown]
# ## 1. KPIs & monthly trend

# %%
kpi = done.groupby("Year").agg(Revenue=("Net_Amount", "sum"), Profit=("Profit_Amount", "sum"),
                               Orders=("Order_ID", "nunique"), Customers=("Customer_ID", "nunique"))
kpi["AOV"] = kpi["Revenue"] / kpi["Orders"]
kpi["Margin_%"] = kpi["Profit"] / kpi["Revenue"] * 100
kpi["Revenue_YoY_%"] = kpi["Revenue"].pct_change() * 100
print(kpi.round(1))
results["kpi_by_year"] = kpi.round(2).reset_index().to_dict("records")

monthly = done.groupby("Month")["Net_Amount"].sum()
fig, ax = plt.subplots()
for yr, c in zip([2023, 2024, 2025], [GREY, ORANGE, BLUE]):
    m = monthly[monthly.index.year == yr]
    ax.plot(m.index.month, m.values / 1e5, marker="o", color=c, label=str(yr), lw=2)
ax.set_xticks(range(1, 13), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
ax.set_ylabel("Revenue (₹ lakh)")
ax.set_title("Monthly revenue by year - clear festive peak in Oct-Nov")
ax.legend()
save_fig("01_monthly_trend")

season_idx = done.groupby(done["Order_Date"].dt.month)["Net_Amount"].sum()
season_idx = season_idx / season_idx.mean() * 100
results["peak_month_index"] = round(season_idx.max(), 1)
results["low_month_index"] = round(season_idx.min(), 1)

# %% [markdown]
# ## 2. Store performance - is anyone in trouble?

# %%
sy = done.pivot_table(index="Store_ID", columns="Year", values="Net_Amount", aggfunc="sum")
sy["YoY_2025_%"] = (sy[2025] / sy[2024] - 1) * 100
sy = sy.join(stores.set_index("Store_ID")[["Store_Name", "Region"]]).sort_values("YoY_2025_%")
print(sy.round(1))
worst = sy.iloc[0]
results["worst_store"] = {"name": worst["Store_Name"], "yoy_pct": round(worst["YoY_2025_%"], 1),
                          "rev_2024": round(worst[2024]), "rev_2025": round(worst[2025])}
results["median_store_yoy_pct"] = round(sy["YoY_2025_%"].median(), 1)

fig, ax = plt.subplots()
colors = [RED if v < 0 else BLUE for v in sy["YoY_2025_%"]]
ax.barh(sy["Store_Name"], sy["YoY_2025_%"], color=colors)
ax.axvline(0, color="black", lw=0.8)
ax.set_xlabel("Revenue growth 2025 vs 2024 (%)")
ax.set_title("Every store grew in 2025 - except T Nagar, Chennai")
save_fig("02_store_yoy")

# When did it start? Monthly revenue of the worst store vs. same month last year
ws = done[done["Store_ID"] == sy.index[0]].groupby("Month")["Net_Amount"].sum()
yoy_m = (ws / ws.shift(12) - 1) * 100
first_bad = yoy_m[(yoy_m.index >= pd.Period("2024-06", "M")) & (yoy_m < -20)].index.min()
results["worst_store_decline_start"] = str(first_bad)
print("Decline started:", first_bad)

# %% [markdown]
# ## 3. Pareto - which products really matter?

# %%
pr = done.groupby(["Product_ID", "Category"])["Net_Amount"].sum().sort_values(ascending=False).reset_index()
pr["Cum_%"] = pr["Net_Amount"].cumsum() / pr["Net_Amount"].sum() * 100
n80 = int((pr["Cum_%"] <= 80).sum()) + 1
results["pareto_products_for_80pct"] = n80
results["pareto_share_of_catalog_pct"] = round(n80 / len(pr) * 100, 1)

fig, ax = plt.subplots()
ax.bar(range(len(pr)), pr["Net_Amount"] / 1e5, color=BLUE)
ax2 = ax.twinx()
ax2.plot(range(len(pr)), pr["Cum_%"], color=ORANGE, lw=2)
ax2.axhline(80, color=GREY, ls="--")
ax2.set_ylim(0, 105)
ax2.grid(False)
ax.set_xlabel("Products (ranked by revenue)")
ax.set_ylabel("Revenue (₹ lakh)")
ax2.set_ylabel("Cumulative %")
ax.set_title(f"{n80} of {len(pr)} products ({n80/len(pr):.0%}) generate 80% of revenue")
save_fig("03_pareto")

cat = done.groupby("Category").agg(Revenue=("Net_Amount", "sum"), Profit=("Profit_Amount", "sum"))
cat["Margin_%"] = cat["Profit"] / cat["Revenue"] * 100
results["category_margin"] = cat.round(1).reset_index().to_dict("records")

disc = done.groupby("Discount_Pct").agg(Avg_Qty=("Quantity", "mean"), Revenue=("Net_Amount", "sum"),
                                         Profit=("Profit_Amount", "sum"))
disc["Margin_%"] = disc["Profit"] / disc["Revenue"] * 100
results["discount_analysis"] = disc.round(2).reset_index().to_dict("records")

# %% [markdown]
# ## 4. RFM segmentation
# **R**ecency (days since last order), **F**requency (number of orders), **M**onetary (total spend).
# Each scored 1-5 by quintile (5 = best), then mapped to named segments marketing can act on.

# %%
SNAPSHOT = pd.Timestamp("2026-01-01")  # "today" for the analysis = day after the data ends
rfm = done.groupby("Customer_ID").agg(Last_Order=("Order_Date", "max"),
                                      Frequency=("Order_ID", "nunique"),
                                      Monetary=("Net_Amount", "sum"))
rfm["Recency"] = (SNAPSHOT - rfm["Last_Order"]).dt.days
# rank first so ties don't break qcut
rfm["R"] = pd.qcut(rfm["Recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
rfm["F"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm["M"] = pd.qcut(rfm["Monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)

def segment(r, f):
    if r >= 4 and f >= 4: return "Champions"
    if r >= 3 and f >= 4: return "Loyal"
    if r >= 4 and f >= 2: return "Potential Loyalists"
    if r >= 4:            return "New / One-time Recent"
    if r <= 2 and f >= 3: return "At Risk"
    if r <= 2:            return "Hibernating / Lost"
    return "Need Attention"
rfm["RFM_Segment"] = [segment(r, f) for r, f in zip(rfm["R"], rfm["F"])]
rfm["RFM_Score"] = rfm["R"].astype(str) + rfm["F"].astype(str) + rfm["M"].astype(str)

seg = rfm.groupby("RFM_Segment").agg(Customers=("Frequency", "size"), Revenue=("Monetary", "sum"),
                                     Avg_Recency=("Recency", "mean"), Avg_Orders=("Frequency", "mean"))
seg["Customers_%"] = seg["Customers"] / seg["Customers"].sum() * 100
seg["Revenue_%"] = seg["Revenue"] / seg["Revenue"].sum() * 100
seg = seg.sort_values("Revenue", ascending=False)
print(seg.round(1))
results["rfm_segments"] = seg.round(1).reset_index().to_dict("records")

fig, ax = plt.subplots()
x = np.arange(len(seg))
ax.bar(x - 0.2, seg["Customers_%"], 0.4, label="% of customers", color=GREY)
ax.bar(x + 0.2, seg["Revenue_%"], 0.4, label="% of revenue", color=BLUE)
ax.set_xticks(x, seg.index, rotation=20, ha="right")
ax.set_ylabel("%")
ax.set_title("RFM segments: a small group of Champions drives most revenue")
ax.legend()
save_fig("04_rfm_segments")

# %% [markdown]
# ## 5. Cohort retention
# Group customers by the **quarter of their first purchase**, then check what % bought again N months later.

# %%
first = done.groupby("Customer_ID")["Order_Date"].min().rename("First")
act = done[["Customer_ID", "Order_Date"]].drop_duplicates().join(first, on="Customer_ID")
act["Cohort"] = act["First"].dt.to_period("Q").astype(str)
act["Months_Since"] = ((act["Order_Date"].dt.year - act["First"].dt.year) * 12
                       + (act["Order_Date"].dt.month - act["First"].dt.month))
coh = act.groupby(["Cohort", "Months_Since"])["Customer_ID"].nunique().unstack(fill_value=0)
retention = coh.div(coh[0], axis=0) * 100
ret_view = retention[[1, 3, 6, 12]].copy()
# hide cells where the cohort is not old enough yet
for c in ret_view.columns:
    for q in ret_view.index:
        if pd.Period(q, "Q").end_time + pd.DateOffset(months=c) > pd.Timestamp("2025-12-31"):
            ret_view.loc[q, c] = np.nan
print(ret_view.round(1))
results["avg_retention_m1"] = round(ret_view[1].mean(), 1)
results["avg_retention_m3"] = round(ret_view[3].mean(), 1)
results["avg_retention_m12"] = round(ret_view[12].mean(), 1)

hm = retention.loc[:, 0:12].copy()
for q in hm.index:
    for c in hm.columns:
        if pd.Period(q, "Q").end_time + pd.DateOffset(months=int(c)) > pd.Timestamp("2025-12-31"):
            hm.loc[q, c] = np.nan
fig, ax = plt.subplots(figsize=(10, 5))
im = ax.imshow(hm.values, cmap="Blues", aspect="auto", vmin=0, vmax=60)
ax.set_xticks(range(hm.shape[1]), hm.columns)
ax.set_yticks(range(hm.shape[0]), [f"{q} (n={coh.loc[q, 0]})" for q in hm.index])
for i in range(hm.shape[0]):
    for j in range(1, hm.shape[1]):
        v = hm.values[i, j]
        if not np.isnan(v):
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7,
                    color="white" if v > 35 else "black")
ax.set_xlabel("Months since first purchase")
ax.set_title("Cohort retention (%) - by quarter of first purchase")
ax.grid(False)
plt.colorbar(im, ax=ax, label="% of cohort active")
save_fig("05_cohort_retention")

# %% [markdown]
# ## 6. Churn prediction (logistic regression)
# **Setup (no data leakage!):**
# - Build features using ONLY data before the cutoff **1 Oct 2025**
# - Population: customers who bought in the 6 months before cutoff (Apr-Sep 2025)
# - Label: **churned = 1** if they made **no purchase in Oct-Dec 2025**
#
# Then apply the trained model to features as of **1 Jan 2026** to score today's customers.

# %%
def build_features(cutoff):
    hist = sales[sales["Order_Date"] < cutoff]
    hc = hist[hist["Order_Status"] == "Completed"]
    active = hc[hc["Order_Date"] >= cutoff - pd.DateOffset(months=6)]["Customer_ID"].unique()
    h12 = hc[hc["Order_Date"] >= cutoff - pd.DateOffset(months=12)]
    f = pd.DataFrame(index=pd.Index(active, name="Customer_ID"))
    f["recency_days"] = (cutoff - hc.groupby("Customer_ID")["Order_Date"].max()).dt.days
    f["orders_12m"] = h12.groupby("Customer_ID")["Order_ID"].nunique()
    f["spend_12m"] = h12.groupby("Customer_ID")["Net_Amount"].sum()
    last3 = hc[hc["Order_Date"] >= cutoff - pd.DateOffset(months=3)].groupby("Customer_ID")["Order_ID"].nunique()
    prev3 = hc[(hc["Order_Date"] < cutoff - pd.DateOffset(months=3))
               & (hc["Order_Date"] >= cutoff - pd.DateOffset(months=6))].groupby("Customer_ID")["Order_ID"].nunique()
    f["orders_last3m"] = last3
    f["orders_prev3m"] = prev3
    f = f.fillna(0)
    f["trend_3m"] = (f["orders_last3m"] - f["orders_prev3m"]) / (f["orders_prev3m"] + 1)
    f["online_share"] = hist[hist["Channel"] == "Online"].groupby("Customer_ID").size() / hist.groupby("Customer_ID").size()
    f["avg_discount"] = hc.groupby("Customer_ID")["Discount_Pct"].mean()
    f["return_rate"] = (hist[hist["Order_Status"] == "Returned"].groupby("Customer_ID")["Order_ID"].nunique()
                        / hist.groupby("Customer_ID")["Order_ID"].nunique())
    f["categories"] = hc.groupby("Customer_ID")["Category"].nunique()
    c = customers.set_index("Customer_ID")
    f["tenure_days"] = (cutoff - c["Signup_Date"]).dt.days.reindex(f.index)
    f["age"] = c["Age"].reindex(f.index)
    tier = c["Loyalty_Tier"].reindex(f.index)
    for t in ["Silver", "Gold", "Platinum"]:
        f[f"tier_{t.lower()}"] = (tier == t).astype(int)
    f = f.fillna({"online_share": 0, "return_rate": 0, "age": customers["Age"].median()}).fillna(0)
    return f

CUTOFF = pd.Timestamp("2025-10-01")
X = build_features(CUTOFF)
future_buyers = set(done[(done["Order_Date"] >= CUTOFF)]["Customer_ID"])
y = (~X.index.isin(future_buyers)).astype(int)
print(f"Training population: {len(X):,} customers, churn rate {y.mean():.1%}")

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced"))
model.fit(X_tr, y_tr)
proba = model.predict_proba(X_te)[:, 1]
auc = roc_auc_score(y_te, proba)
print(f"Test ROC-AUC: {auc:.3f}")
print(classification_report(y_te, (proba >= 0.5).astype(int), target_names=["Stays", "Churns"]))

coef = pd.Series(model[-1].coef_[0], index=X.columns).sort_values()
results["churn_model"] = {"train_population": len(X), "churn_rate_pct": round(y.mean() * 100, 1),
                          "test_auc": round(auc, 3),
                          "top_churn_drivers": coef.tail(3).round(2).to_dict(),
                          "top_retention_drivers": coef.head(3).round(2).to_dict()}

fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.5))
fpr, tpr, _ = roc_curve(y_te, proba)
a1.plot(fpr, tpr, color=BLUE, lw=2, label=f"AUC = {auc:.2f}")
a1.plot([0, 1], [0, 1], color=GREY, ls="--")
a1.set_xlabel("False positive rate"); a1.set_ylabel("True positive rate")
a1.set_title("ROC curve"); a1.legend()
a2.barh(coef.index, coef.values, color=[RED if v > 0 else GREEN for v in coef.values])
a2.set_title("What drives churn? (red = more risk)")
a2.axvline(0, color="black", lw=0.8)
save_fig("06_churn_model")

# Score today's customers
X_now = build_features(SNAPSHOT)
churn_now = pd.Series(model.predict_proba(X_now)[:, 1], index=X_now.index, name="Churn_Probability")
band = pd.cut(churn_now, [-0.01, 0.4, 0.7, 1.0], labels=["Low", "Medium", "High"])
results["churn_scored_customers"] = len(churn_now)
results["churn_high_risk_customers"] = int((band == "High").sum())
results["churn_high_risk_spend_12m"] = round(X_now.loc[band == "High", "spend_12m"].sum())

# %% [markdown]
# ## 7. A/B test - "Festive Early Access" campaign (Sept 2025)
# **H0:** the campaign has no effect on 30-day purchase rate.  **H1:** it changes the purchase rate.
# Test: two-proportion z-test (conversion) + Welch t-test (revenue per customer). Significance level α = 0.05.

# %%
g = campaign.groupby("Test_Group").agg(Customers=("Customer_ID", "size"),
                                       Buyers=("Purchased_30D", "sum"),
                                       Revenue=("Revenue_30D", "sum"))
g["Conversion_%"] = g["Buyers"] / g["Customers"] * 100
g["Revenue_per_Customer"] = g["Revenue"] / g["Customers"]
print(g.round(2))

n1, n2 = g.loc["Control", "Customers"], g.loc["Treatment", "Customers"]
x1, x2 = g.loc["Control", "Buyers"], g.loc["Treatment", "Buyers"]
p1, p2 = x1 / n1, x2 / n2
p_pool = (x1 + x2) / (n1 + n2)
z = (p2 - p1) / np.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
p_value = 2 * (1 - stats.norm.cdf(abs(z)))
se_diff = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
ci = ((p2 - p1) - 1.96 * se_diff, (p2 - p1) + 1.96 * se_diff)
rev_t = stats.ttest_ind(campaign.loc[campaign["Test_Group"] == "Treatment", "Revenue_30D"],
                        campaign.loc[campaign["Test_Group"] == "Control", "Revenue_30D"], equal_var=False)
# minimum detectable effect with this sample size (80% power, alpha 0.05)
mde = (1.96 + 0.84) * np.sqrt(2 * p1 * (1 - p1) / ((n1 + n2) / 2))

ab = {"control_conv_pct": round(p1 * 100, 2), "treatment_conv_pct": round(p2 * 100, 2),
      "abs_lift_pp": round((p2 - p1) * 100, 2), "rel_lift_pct": round((p2 / p1 - 1) * 100, 1),
      "ci95_pp": [round(ci[0] * 100, 2), round(ci[1] * 100, 2)],
      "z": round(z, 3), "p_value": round(p_value, 4), "significant": bool(p_value < 0.05),
      "rev_per_cust_control": round(g.loc["Control", "Revenue_per_Customer"], 2),
      "rev_per_cust_treatment": round(g.loc["Treatment", "Revenue_per_Customer"], 2),
      "revenue_t_pvalue": round(rev_t.pvalue, 4), "mde_pp": round(mde * 100, 2),
      "n_control": int(n1), "n_treatment": int(n2)}
results["ab_test"] = ab
print(json.dumps(ab, indent=2))

fig, ax = plt.subplots(figsize=(6, 4.5))
errs = [1.96 * np.sqrt(p * (1 - p) / n) * 100 for p, n in [(p1, n1), (p2, n2)]]
ax.bar(["Control", "Treatment"], [p1 * 100, p2 * 100], yerr=errs, capsize=8, color=[GREY, BLUE])
for i, v in enumerate([p1 * 100, p2 * 100]):
    ax.text(i, v / 2, f"{v:.1f}%", ha="center", color="white", fontsize=12, weight="bold")
ax.set_ylabel("Purchased within 30 days (%)")
ax.set_title(f"A/B test: +{(p2-p1)*100:.1f} pp lift, p = {p_value:.3f}")
save_fig("07_ab_test")

# %% [markdown]
# ## 8. Revenue forecast (next 3 months)
# We compare two models and keep the one with the lower **back-test** error (MAPE on Jul-Dec 2025,
# i.e. we pretend we didn't know those 6 months):
#
# - **A. Regression:** `log(revenue) = a + b·t + c·log(t) + month-of-year dummies`
# - **B. Seasonal naive × recent growth:** `same month last year × (last 3 months revenue / same 3 months LY)`
#
# Lesson: always test a simple baseline - a fancy model that can't beat it isn't worth using.

# %%
ms = monthly.copy()
ms.index = ms.index.to_timestamp()

def model_regression(hist, idx):
    t0 = hist.index[0]
    def design(ix):
        t = ((ix.year - t0.year) * 12 + ix.month - t0.month).values
        return np.column_stack([np.ones(len(ix)), t, np.log1p(t)] +
                               [(ix.month == m).astype(float) for m in range(2, 13)])
    beta, *_ = np.linalg.lstsq(design(hist.index), np.log(hist.values), rcond=None)
    return np.exp(design(idx) @ beta)

def model_seasonal_growth(hist, idx, k=3):
    growth = hist.iloc[-k:].sum() / hist.shift(12).iloc[-k:].sum()
    # horizon may extend beyond hist; fall back to the forecasts we already made
    out = []
    for d in idx:
        ly = d - pd.DateOffset(years=1)
        out.append(hist[ly] * growth)
    return np.array(out)

train = ms[ms.index < "2025-07-01"]
test = ms[ms.index >= "2025-07-01"]
mape = lambda p: np.mean(np.abs(p - test.values) / test.values) * 100
cands = {"Regression (trend + seasonality)": model_regression,
         "Seasonal naive x recent growth": model_seasonal_growth}
bt = {name: f(train, test.index) for name, f in cands.items()}
scores = {name: mape(p) for name, p in bt.items()}
for name, s in scores.items():
    print(f"Back-test MAPE  {name:<35} {s:5.1f}%")
best = min(scores, key=scores.get)
print("Chosen model:", best)
pred_test = bt[best]
log_err_sd = np.std(np.log(test.values / pred_test), ddof=1)

fut = pd.date_range("2026-01-01", periods=3, freq="MS")
fc = cands[best](ms, fut)
lo, hi = fc * np.exp(-1.96 * log_err_sd), fc * np.exp(1.96 * log_err_sd)
fc_q1_ly = ms[(ms.index >= "2025-01-01") & (ms.index < "2025-04-01")].sum()
results["forecast"] = {"model": best,
                       "backtest_mape_pct": {k: round(v, 1) for k, v in scores.items()},
                       "months": [d.strftime("%Y-%m") for d in fut],
                       "forecast": [round(v) for v in fc], "lower": [round(v) for v in lo],
                       "upper": [round(v) for v in hi],
                       "q1_2026_total": round(fc.sum()), "q1_2025_actual": round(fc_q1_ly),
                       "q1_growth_pct": round((fc.sum() / fc_q1_ly - 1) * 100, 1)}
print(results["forecast"])

fig, ax = plt.subplots()
ax.plot(ms.index, ms.values / 1e5, color=BLUE, lw=2, label="Actual")
ax.plot(test.index, pred_test / 1e5, color=ORANGE, ls="--", label=f"Back-test (MAPE {scores[best]:.1f}%)")
ax.plot(fut, fc / 1e5, color=GREEN, marker="o", lw=2, label="Forecast Q1-2026")
ax.fill_between(fut, lo / 1e5, hi / 1e5, color=GREEN, alpha=0.2, label="95% interval")
ax.set_ylabel("Revenue (₹ lakh)")
ax.set_title("Monthly revenue: actual, back-test and 3-month forecast")
ax.legend()
save_fig("08_forecast")

# %% [markdown]
# ## 9. Save outputs for Power BI

# %%
seg_out = rfm[["Recency", "Frequency", "Monetary", "R", "F", "M", "RFM_Score", "RFM_Segment"]].copy()
seg_out = seg_out.join(churn_now).join(band.rename("Churn_Risk_Band").astype(str))
seg_out["Churn_Risk_Band"] = seg_out["Churn_Risk_Band"].replace("nan", "Inactive (not scored)")
seg_out = seg_out.reset_index().rename(columns={"Monetary": "Lifetime_Revenue", "Recency": "Recency_Days",
                                                "Frequency": "Lifetime_Orders"})

fc_out = pd.concat([
    pd.DataFrame({"Month_Start": ms.index, "Revenue": ms.values, "Lower": np.nan, "Upper": np.nan, "Type": "Actual"}),
    pd.DataFrame({"Month_Start": fut, "Revenue": fc, "Lower": lo, "Upper": hi, "Type": "Forecast"}),
])
fc_out["Revenue"] = fc_out["Revenue"].round(2)

ab_out = g.reset_index()
ab_out["P_Value"] = ab["p_value"]
ab_out["Significant"] = ab["significant"]

outputs = {"ml_customer_segments": seg_out, "ml_sales_forecast": fc_out, "ml_ab_test_summary": ab_out}
if IN_FABRIC:
    for name, df in outputs.items():
        spark.createDataFrame(df).write.mode("overwrite").format("delta") \
             .option("overwriteSchema", "true").saveAsTable(name)
        print("saved", name)
else:
    for name, df in outputs.items():
        df.to_csv(ROOT / "data" / "gold" / f"{name}.csv", index=False)
    with open(ROOT / "docs" / "analysis_results.json", "w") as fh:
        json.dump(results, fh, indent=2, default=str)
    print("saved outputs to data/gold and docs/analysis_results.json")
