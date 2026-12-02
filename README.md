# UrbanCart Retail Analytics Platform on Microsoft Fabric

An end-to-end analytics project: **raw data → Lakehouse (Bronze/Silver) → Warehouse (Gold star schema) → Python analytics (RFM, cohorts, churn ML, A/B test, forecast) → Power BI (Direct Lake, DAX, RLS)**.

**Tools:** Microsoft Fabric (Data Pipelines, Lakehouse, PySpark Notebooks, Warehouse, Direct Lake, Data Activator) · Power BI · T-SQL · Python (pandas, scikit-learn, SciPy) · Excel

## The business problem
UrbanCart is a retailer with 11 stores across India plus an online store. Management asked:
1. How is the business performing, and why is growth slowing?
2. Is any store or product line underperforming?
3. Who are our best customers, and who is about to leave?
4. Did the September 2025 marketing campaign actually work?
5. What revenue should we plan for next quarter?

## Key findings ([full report](docs/insights_report.md))
| | Finding |
|---|---|
| 📈 | Revenue **+22%** in 2025 to ₹4.30 Cr, but growth is slowing (it was +53% in 2024) |
| 🏬 | **T Nagar, Chennai fell 36%** while every other store grew. The decline started Feb 2025 |
| 💸 | **30% discounts run at a negative margin** and don't increase units per order |
| 👑 | **24% of customers (Champions) generate 52% of revenue** |
| 🎯 | The campaign lifted conversion **+4.1 pp (p = 0.005)**, about **₹2.2 L** incremental revenue |
| ⚠️ | **460 high-risk customers** flagged by the churn model (AUC 0.73) |
| 🔮 | Q1-2026 forecast **₹97 L (+12% YoY)** |

![Monthly trend](docs/images/01_monthly_trend.png)

## Architecture (Medallion)
```
 SOURCES                    BRONZE              SILVER                 GOLD                      SERVE
 ─────────                  ──────              ──────                 ────                      ─────
 sales_transactions.csv ┐                                          ┌ dim_date
 customers.csv  (CRM)   ├─► Pipeline ─► Files/bronze ─► Notebook ─► silver_* ─► SQL ─► │ dim_customer   ─► Semantic model ─► Power BI
 products.xlsx          │   (Copy)      (raw files)    (PySpark)   Delta tables  (T-SQL)│ dim_product       (Direct Lake)     report + RLS
 stores.xlsx            │                              clean+DQ log                    │ dim_store                           + Activator
 campaign_ab_test.csv   ┘                                                              └ fact_sales, fact_campaign
                                                        └─► Notebook 02 (Python ML) ─► customer_analytics, sales_forecast
               └──────────────── all orchestrated + scheduled by one Data Pipeline ────────────────┘
```

## Repository structure
```
retail-analytics-fabric/
├── data/
│   ├── raw/                 # Bronze: 5 messy source files (generated)
│   ├── silver/              # created by scripts/local_pipeline.py
│   └── gold/                # star schema CSVs + ML outputs (load into Power BI Desktop)
├── scripts/
│   ├── generate_data.py     # creates the realistic, deliberately dirty dataset
│   ├── local_pipeline.py    # runs Bronze → Silver → Gold on your laptop (DuckDB)
│   └── py_to_ipynb.py       # converts notebooks/*.py → .ipynb for Fabric
├── notebooks/
│   ├── 01_bronze_to_silver  # PySpark cleaning → Delta tables  (Fabric)
│   └── 02_advanced_analysis # RFM, cohorts, churn ML, A/B test, forecast (Fabric or local)
├── sql/
│   ├── 01_create_gold_tables.sql
│   ├── 02_load_gold.sql             # cross-database load + reconciliation
│   ├── 03_views.sql                 # window functions: LAG, RANK, running totals, cohorts
│   ├── 04_business_questions.sql    # 10 interview-style questions
│   └── 05_load_analytics_outputs.sql
├── powerbi/
│   ├── 01_semantic_model.md         # relationships, date table, parameters
│   ├── 02_dax_measures.dax          # 50+ measures (time intelligence, ranking, what-if)
│   ├── 03_report_pages.md           # 6-page report design
│   ├── 04_row_level_security.md
│   └── urbancart_theme.json
└── docs/
    ├── FABRIC_SETUP_GUIDE.md        # click-by-click Fabric instructions
    ├── insights_report.md           # business findings + recommendations
    ├── analysis_results.json
    └── images/                      # charts
```

## How to run

### A. Locally (no Fabric needed: good for learning first)
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/generate_data.py        # 1. create raw data
python scripts/local_pipeline.py       # 2. Silver + Gold (runs the real SQL files in DuckDB)
python notebooks/02_advanced_analysis.py   # 3. analysis + charts
```
Then open **Power BI Desktop**, go to **Get Data**, then **Text/CSV**, and load `data/gold/*.csv`.

> If `pip install scikit-learn` fails with "filename too long", move the project to a short path like `C:\projects\`.

### B. In Microsoft Fabric (the real project)
Follow [docs/FABRIC_SETUP_GUIDE.md](docs/FABRIC_SETUP_GUIDE.md).

## Data-quality issues found and fixed
| Issue | Rows | Fix |
|---|---|---|
| Exact duplicate rows (POS double-load) | 1,520 | Removed |
| Dates in DD/MM/YYYY mixed with YYYY-MM-DD | 18,891 | Parsed both formats |
| Inconsistent payment method text (`upi`, `CREDIT CARD `) | ~10% | Standardised |
| Missing discount | 1,271 | Set to 0 (business rule) |
| Negative quantity (sign typo) | 248 | Absolute value + flag |
| Missing quantity | 506 | Dropped and logged |
| Duplicate customers (case differences) | 45 | De-duplicated on ID |
| City variants (`Bangalore`, `  chennai `) | ~15% | Trim, proper case, mapping |
| Impossible ages (150) | 21 | Set to null |

## Resume bullet
> Built an end-to-end retail analytics platform on **Microsoft Fabric** using a **Medallion architecture** (Data Pipelines, Lakehouse, PySpark, Warehouse). I cleaned 128K transactions with 9 data-quality rules, modelled a **star schema** in T-SQL, ran **RFM segmentation, cohort retention, a churn model (AUC 0.73), an A/B test (p = 0.005) and forecasting** in Python, and delivered a 6-page **Power BI** report in **Direct Lake** mode with time-intelligence DAX and dynamic **RLS**. Findings included a store decline of 36%, loss-making 30% discounts and ₹2.2 L in incremental campaign revenue.

*Data is synthetic, generated by `scripts/generate_data.py` (seed 42), so results are reproducible.*
