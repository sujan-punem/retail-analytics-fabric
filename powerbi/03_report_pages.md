# Power BI Report: Page-by-Page Build Guide

**Canvas:** 16:9, 1280 × 720. **Theme:** import `powerbi/urbancart_theme.json` (*View*, *Themes*, *Browse for themes*).
**On every page:**
- A left navigation bar with page buttons (*Insert*, *Buttons*, *Navigator*, *Page navigator*)
- A slicer panel with **Year**, **Region**, **Channel**
- The `[Last Refreshed]` measure in a small card at the bottom

Design rules: no more than 6–8 visuals per page, KPIs at the top, details lower down, and every chart title states the insight.

---

## Page 1: Executive Overview
*Question: how is the business doing?*

| Visual | Fields |
|---|---|
| 5 KPI cards (new card visual) | `[Revenue]`, `[Profit]`, `[Orders]`, `[AOV]`, `[Active Customers]`. Reference label: `[Revenue YoY Label]`, coloured by `[YoY Colour]` |
| Line chart | X: `dim_date[Year_Month]`. Y: `[Revenue]`, `[Revenue LY]` |
| Clustered bar | `dim_store[Region]` × `[Revenue]`, tooltip `[Revenue YoY %]` |
| Donut | `fact_sales[Channel]` × `[Revenue]` |
| Card | `[Profit Margin %]` |

Add a **Field parameter slicer** (`Metric Selector`) so the line chart can switch between Revenue, Profit, Orders and AOV.

## Page 2: Sales and Store Analysis
*Question: where are we growing or shrinking?*

| Visual | Fields |
|---|---|
| Matrix | Rows: `Region` > `Store_Name`. Columns: `Year`. Values: `[Revenue]`, `[Revenue YoY %]`. Conditional formatting: red/green background on YoY |
| Map (or Azure Map) | Location `dim_store[City]`, bubble size `[Revenue]` |
| Line chart | `dim_date[Year_Month]` × `[Revenue]`, legend `dim_store[Store_Name]` (with the store slicer) |
| Column chart | `dim_date[Month_Name]` × `[Revenue]`, legend `Year`, to show seasonality |
| Card | `[Selected Store Title]` as the dynamic page title |

**Drill-through:** create a hidden page called **Store Detail**, add `dim_store[Store_Name]` to its *Drill-through* well, and show monthly trend, top products and the payment mix. Right-click any store and choose *Drill through*.

**What to highlight:** T Nagar (Chennai) is down about 36% in 2025 while every other store grew. Use a *Smart narrative* or a text box to call it out.

## Page 3: Customer Insights
*Question: who are our customers, and who might we lose?*

| Visual | Fields |
|---|---|
| Cards | `[Active Customers]`, `[New Customers]`, `[Returning Customers]`, `[High Risk Customers]`, `[High Risk Lifetime Value]` |
| Clustered bar | `customer_analytics[RFM_Segment]` × count of customers and `[Segment Revenue Share %]` |
| Matrix (heatmap) | Rows `dim_customer[Cohort_Month]`, values from `vw_cohort_retention` (optional: import that view) or a scatter of R vs F |
| Donut | `customer_analytics[Churn_Risk_Band]` |
| Table | Top 20 high-risk customers: `Full_Name`, `Loyalty_Tier`, `Lifetime_Revenue`, `Churn_Probability` (filtered to band = High), sorted by revenue |
| Column chart | `dim_customer[Age_Group]` × `[Revenue per Customer]` |

**Custom tooltip page:** create a page sized as a *Tooltip* showing a customer's R, F and M scores, then assign it to the RFM bar chart.

## Page 4: Product Performance
*Question: which products and categories really matter?*

| Visual | Fields |
|---|---|
| Combo chart (Pareto) | X: `dim_product[Product_Name]` sorted by Revenue desc. Columns: `[Revenue]`. Line: `[Pareto Cumulative %]` with a constant line at 80% |
| Bar | Top N products: `Product_Name` × `[Revenue]`, visual filter `[Is In Top N] = 1`, with a **Top N slider** |
| Scatter | `dim_product[Category]`: X `[Revenue]`, Y `[Profit Margin %]`, size `[Units Sold]` |
| Matrix | `Category` > `Sub_Category` × `[Revenue]`, `[Profit Margin %]`, `[Return Rate %]` |
| What-if | Slider `Discount Change %` with a card showing `[Profit What-If]` vs `[Profit]` |
| Column | `fact_sales[Discount_Pct]` × `[Profit Margin %]`, showing that 30% discounts lose money |

## Page 5: Campaign Results (A/B test)
*Question: did "Festive Early Access" work?*

| Visual | Fields |
|---|---|
| Cards | `[Conversion Control %]`, `[Conversion Treatment %]`, `[Conversion Lift (pp)]`, `[Incremental Revenue]` |
| Clustered column | `fact_campaign[Test_Group]` × `[Campaign Conversion %]` and `[Revenue per Recipient]` |
| Card (large text) | `[AB Verdict]` |
| Text box | Method: two-proportion z-test, α = 0.05, 95% CI of the lift (copy the numbers from `docs/insights_report.md`) |

## Page 6: Forecast
*Question: what should we plan for next quarter?*

| Visual | Fields |
|---|---|
| Line chart | X: `dim_date[Year_Month]` (filter 2024-01 to 2026-03). Y: `[Actual Revenue (chart)]`, `[Forecast Revenue]`, `[Forecast Lower]`, `[Forecast Upper]`. Use *error bars* or a shaded band for lower/upper |
| Cards | Q1-2026 forecast total, and Q1-2025 actual |
| Text box | Model and back-test accuracy (MAPE) from the notebook |

Also try Power BI's own **Analytics pane, Forecast** on a plain revenue line, and compare it with the Python forecast. That's a good interview talking point.

---

## Finishing touches
- **Bookmarks:** "Show filters" / "Hide filters" toggle for the slicer panel.
- **Sync slicers** across pages (*View*, *Sync slicers*).
- **Accessibility:** alt text on every visual, enough colour contrast, and tab order.
- **Performance analyzer** (*Optimize* tab): check that every visual loads in under 1 second.
- **Mobile layout** for Page 1.
- **Publish** to the Fabric workspace, then create an **App** for business users.

## Data Activator alert (Fabric)
On the Page 1 revenue line chart, select **Set alert** (Activator). Condition: weekly `[Revenue]` **decreases by more than 15%**. Action: email the regional manager.
This shows "real-time / proactive analytics", which is a Fabric differentiator.
