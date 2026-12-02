# How to Learn from This Project (5 weeks, 2–3 hours a day)

Don't just read the code. For each step: **(1) read the business question, (2) try it yourself, (3) compare with the solution, (4) explain it out loud as if in an interview.**

## Week 1: Understand the data (Excel + Python basics)
- [ ] Run `scripts/generate_data.py`. Open `data/raw/*.csv` and `.xlsx` in **Excel**.
- [ ] In Excel, find the dirty data yourself: duplicates, mixed dates, odd spellings. Use filters, `COUNTIF` and pivot tables.
- [ ] Build a quick pivot of revenue by month and by store in Excel.
- [ ] Read `generate_data.py`. What business stories are hidden in it?

## Week 2: Cleaning (Silver layer)
- [ ] Read `notebooks/01_bronze_to_silver.py` one cell at a time. For each step, write in one line *why* it's needed.
- [ ] Compare it with the pandas version in `scripts/local_pipeline.py`. Same logic, different tool.
- [ ] Run `local_pipeline.py` and check `data/silver/dq_log.csv`.
- [ ] **Exercise:** add a new rule that flags orders where `Unit_Price` differs from the product's `List_Price`.

## Week 3: SQL and the star schema (Gold layer)
- [ ] Draw the star schema on paper before reading `01_create_gold_tables.sql`.
- [ ] Read `02_load_gold.sql`. Why do Silver and Gold totals need to reconcile?
- [ ] For each view in `03_views.sql`, explain what `LAG`, `RANK`, `ROWS BETWEEN` and `PARTITION BY` do.
- [ ] **Solve the 10 questions in `04_business_questions.sql` yourself first**, then check `data/gold/business_questions_answers.txt`.

## Week 4: Python analytics
- [ ] Run `notebooks/02_advanced_analysis.py` section by section.
- [ ] RFM: change the segment rules. How do the numbers move?
- [ ] Churn: what is data leakage, and how does the cutoff date prevent it?
- [ ] A/B test: compute the z-test by hand for one group pair. What does p = 0.005 mean in plain words?
- [ ] Forecast: why can a simple model beat a complex one?

## Week 5: Power BI + Fabric
- [ ] Load `data/gold/*.csv` into Power BI Desktop and build the model (`powerbi/01_semantic_model.md`).
- [ ] Type every DAX measure yourself (don't copy-paste) and check it against the SQL answers.
- [ ] Build the six report pages.
- [ ] Start the Fabric trial and follow `docs/FABRIC_SETUP_GUIDE.md` end to end.
- [ ] Record your 3–5 minute demo video.

## Interview questions this project prepares you for
1. Walk me through your project architecture. Why Medallion?
2. Lakehouse vs Warehouse in Fabric: when would you use each?
3. What is Direct Lake, and how is it different from Import and DirectQuery?
4. How did you handle dirty data? Give 3 examples.
5. Fact vs dimension tables. Why a star schema?
6. Explain `CALCULATE` and filter context. How does `SAMEPERIODLASTYEAR` work?
7. How does dynamic RLS work? Who isn't restricted by it?
8. Explain RFM. What action would you take for "At Risk" customers?
9. How did you validate the A/B test? What is a p-value?
10. How did you evaluate the churn model? What is AUC?
11. What would you do next with more time or data?

## Certification mapping
| Project part | PL-300 | DP-600 |
|---|---|---|
| Power Query / data cleaning | ✅ Prepare the data | ✅ Prepare data |
| Star schema, relationships, date table | ✅ Model the data | ✅ Implement semantic models |
| DAX, time intelligence, what-if | ✅ Model the data | ✅ |
| Report pages, drill-through, bookmarks | ✅ Visualize & analyze | |
| RLS, workspace, app, endorsement | ✅ Manage & secure | ✅ |
| Lakehouse, Warehouse, Pipelines, Notebooks | | ✅ Prepare & serve data |
| Direct Lake, deployment pipelines, Git | | ✅ Maintain a solution |
