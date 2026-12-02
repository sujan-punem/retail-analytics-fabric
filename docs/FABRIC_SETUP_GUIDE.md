# Microsoft Fabric: Step-by-Step Setup

Follow these steps in order. Each one says what to click and what you're learning.
Fabric's menus change from time to time. If a button has moved, search for it in the workspace's **+ New item** dialog.

---

## Step 0: Get Fabric access (free)
1. Go to **app.fabric.microsoft.com** and sign in with a **work or school** account. Personal Gmail/Outlook accounts don't work.
   - No work account? Sign up for the **Microsoft 365 Developer Program**, or use a college email.
2. Click your profile picture and choose **Start trial**. You get a 60-day Fabric trial capacity.
3. Create a workspace named **`UrbanCart-Analytics`** and make sure its license mode is **Trial** (Workspace settings, License info).

## Step 1: Create the Lakehouse (Bronze and Silver)
1. In the workspace, choose **+ New item**, then **Lakehouse**, and name it **`Retail_Lakehouse`**.
2. In the **Files** section, create a folder **`bronze`**.

**Learn:** a Lakehouse has **Files**, which can hold anything (CSV, Excel, JSON), and **Tables**, which are Delta tables queryable with SQL and Spark.

## Step 2: Ingest raw data with a Data Pipeline
The simple way: in the Lakehouse, right-click `Files/bronze` and choose **Upload files**, then upload the 5 files from `data/raw/`.

The real-world way, which is worth doing at least once:
1. **+ New item**, then **Data pipeline**, named `pl_ingest_retail`.
2. Add a **Copy data** activity. Source: a folder (upload the files to OneDrive or SharePoint, or use an Azure Blob container). Destination: `Retail_Lakehouse`, `Files/bronze`.
3. Run it, and open **Output** to see rows read and written.

**Bonus (SQL source):** create a **SQL database** in Fabric, load `customers.csv` into it, and copy that table with the pipeline. This is how you'd pull from a real CRM.

## Step 3: Bronze to Silver with a Notebook (PySpark)
1. In the workspace, choose **Import**, then **Notebook**, then **From this computer**, and pick `notebooks/01_bronze_to_silver.ipynb`.
2. Open it. In the left **Explorer**, choose **Add data items**, then **Existing data source**, then `Retail_Lakehouse`.
3. Click **Run all**. The first run takes about 1–2 minutes while Spark starts.
4. Refresh **Tables**. You should see `silver_sales`, `silver_customers`, `silver_products`, `silver_stores`, `silver_campaign`, `silver_dim_date` and `dq_log`.

**Learn:** Spark DataFrames, cleaning rules, Delta tables, data-quality logging.
**Alternative:** load the two Excel files with a **Dataflow Gen2** (Power Query online). It's the same Power Query you know from Power BI.

## Step 4: Create the Warehouse (Gold)
1. **+ New item**, then **Warehouse**, named **`Retail_Warehouse`**.
2. **New SQL query**: paste and run `sql/01_create_gold_tables.sql`.
3. New query: run `sql/02_load_gold.sql`. The final SELECT should show **identical** row counts and net amounts for Silver and Gold.
4. New query: run `sql/03_views.sql`. If the editor complains about `GO`, run each `CREATE OR ALTER VIEW` block on its own.
5. Practise with `sql/04_business_questions.sql`. Try writing each query yourself first.

**Learn:** a Warehouse is full T-SQL (inserts, updates, transactions). The three-part name `Retail_Lakehouse.dbo.table` lets it read the Lakehouse with no data copy.

## Step 5: Advanced analysis notebook
1. Import `notebooks/02_advanced_analysis.ipynb` and attach `Retail_Lakehouse`.
2. Click **Run all**. It writes `ml_customer_segments`, `ml_sales_forecast` and `ml_ab_test_summary` to the Lakehouse, and the charts to `Files/charts`.
3. In the Warehouse, run `sql/05_load_analytics_outputs.sql`.

## Step 6: Orchestrate everything in one pipeline
Edit `pl_ingest_retail` so it runs end to end:
```
Copy data  ->  Notebook 01  ->  Script (02_load_gold.sql)  ->  Notebook 02  ->  Script (05_load_analytics_outputs.sql)
```
- Use the **Notebook** activity for the notebooks and the **Script** activity (connected to `Retail_Warehouse`) for the SQL.
- Link each activity with the **On success** (green) arrow.
- Add an **Office 365 Outlook** activity on **On failure** that emails you.
- **Schedule** the pipeline to run daily at 06:00.

**Learn:** orchestration, dependencies, error handling and scheduling. These come up in DP-600 and DP-700.

## Step 7: Semantic model and Power BI report
1. Follow `powerbi/01_semantic_model.md`: create the model from the Warehouse, set up relationships, and mark the date table.
2. Add every measure from `powerbi/02_dax_measures.dax`.
3. Add the roles from `powerbi/04_row_level_security.md`.
4. Build the six pages from `powerbi/03_report_pages.md`. You can build in the browser, or in **Power BI Desktop** by going to **Get data**, then **OneLake data hub**, and picking the semantic model.

## Step 8: Extras that impress
- **Data Activator** alert on revenue drops (Page 1 chart, **Set alert**).
- **Deployment pipeline** (Dev, Test, Prod workspaces) to show you know release management.
- **Git integration**: connect the workspace to a GitHub or Azure DevOps repo (Workspace settings, Git integration).
- **Endorsement**: mark the semantic model as **Promoted**.
- **Sensitivity label** on the report (Confidential).

## Step 9: Show it off
- Take screenshots of: the workspace item list, the pipeline run (all green), the Lakehouse tables, the model diagram, and each report page.
- Record a 3–5 minute video walkthrough (problem, architecture, demo, 3 key insights).
- Push everything to GitHub. The `README.md` is ready to use.
- Before the trial ends, **export** the report as a `.pbix` (from Desktop) and screenshots, so your portfolio survives.
