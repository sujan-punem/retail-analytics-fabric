# UrbanCart Retail: Business Insights Report
**Period analysed:** Jan 2023 – Dec 2025 · **Prepared by:** *your name* · **Data:** 126,180 order lines, 5,000 customers, 120 products, 12 stores

> All numbers come from `notebooks/02_advanced_analysis` and `sql/04_business_questions.sql`.
> Data is synthetic, generated for this portfolio project.

---

## Executive summary
1. **Revenue grew 22% in 2025** (₹4.30 Cr), but growth is **slowing** (it was +53% in 2024). Q4-2025 was only about 12% above Q4-2024.
2. **One store is failing.** T Nagar, Chennai fell **36%** in 2025 while the median store grew 28%. The decline began in **Feb 2025**.
3. **Deep discounts destroy profit.** Orders at a 30% discount run at a **-0.5% margin**, and bigger discounts **did not increase quantity per order** (1.88 units at 0% vs 1.88 at 30%).
4. **A quarter of customers make half the revenue.** The 1,049 "Champions" (24% of customers) generate **52% of revenue**.
5. **The Sept-2025 campaign worked:** a **+4.1 percentage-point** lift in 30-day conversion (19.7% → 23.8%, **p = 0.005**), worth about **₹2.2 L** in incremental revenue.
6. **460 customers are at high risk of churning.** They spent **₹13.9 L** in the last 12 months.

---

## 1. Business performance

| Year | Revenue | Profit | Margin | Orders | AOV | Customers | YoY |
|---|---|---|---|---|---|---|---|
| 2023 | ₹2.29 Cr | ₹0.56 Cr | 24.6% | 13,948 | ₹1,643 | 2,365 | – |
| 2024 | ₹3.52 Cr | ₹0.88 Cr | 24.9% | 21,547 | ₹1,632 | 3,151 | +53.4% |
| 2025 | ₹4.30 Cr | ₹1.07 Cr | 24.9% | 26,671 | ₹1,611 | 3,729 | +22.2% |

- Growth comes from **more customers and more orders**, not bigger baskets. AOV is flat and slightly down.
- **Seasonality is strong.** The peak month (Nov) is at **155%** of an average month, and the weakest (Feb) is at **71%**. Oct–Dec brings in about 33–36% of annual revenue.
- The online share is steady at about **37%**.

**Recommendation:** plan inventory and staffing for a roughly 1.5× Oct–Nov peak. Test basket-building tactics such as bundles and "buy 2 save 10%", because AOV is not growing.

## 2. Store performance
![Store YoY](images/02_store_yoy.png)

- **UrbanCart T Nagar (Chennai): ₹18.2 L → ₹11.6 L (-36%).** Monthly year-on-year figures show the drop starting in **Feb 2025** and staying there. That pattern suggests an external shock, such as a new competitor or road works, rather than seasonality.
- Every other store grew between 11% and 40%.

**Recommendation:** run a local competitor audit and customer survey in T Nagar. Consider a targeted local promotion, and route Chennai customers to online (with free delivery) to protect the relationship.

## 3. Products and categories
![Pareto](images/03_pareto.png)

| Category | Revenue share | Margin |
|---|---|---|
| Clothing | 29% | 39.3% |
| Groceries | 24% | **5.8%** |
| Electronics | 16% | 14.5% |
| Home & Kitchen | 15% | 24.2% |
| Beauty | 9% | **47.2%** |
| Sports | 7% | 27.9% |

- **49 of 120 products (41%) generate 80% of revenue.**
- **Groceries** bring 24% of revenue but only about 6% of profit. They drive traffic, not margin.
- **Beauty** has the best margin but only a 9% share, which makes it a growth opportunity.

**Discounts:**

| Discount | 0% | 10% | 20% | 30% |
|---|---|---|---|---|
| Avg units per line | 1.88 | 1.87 | 1.86 | 1.88 |
| Margin | 29.9% | 22.2% | 12.5% | **-0.5%** |

**Recommendation:** cap discounts at 20% and stop 30% discounts. They lose money and don't lift volume. Cross-sell Beauty to Grocery shoppers.

## 4. Customers: RFM segmentation
![RFM](images/04_rfm_segments.png)

| Segment | Customers | % customers | % revenue | Action |
|---|---|---|---|---|
| Champions | 1,049 | 23.7% | 52.2% | VIP perks, early access, referrals |
| At Risk | 661 | 14.9% | 15.5% | **Win-back campaign now**: they used to buy often |
| Loyal | 407 | 9.2% | 15.1% | Upsell, move to a higher loyalty tier |
| Potential Loyalists | 599 | 13.5% | 6.9% | Second-purchase incentives |
| Hibernating / Lost | 1,108 | 25.1% | 5.5% | Low-cost reactivation emails only |
| Need Attention | 477 | 10.8% | 4.4% | Personalised recommendations |
| New / One-time Recent | 121 | 2.7% | 0.4% | Onboarding journey |

**"At Risk" is the most valuable segment to act on.** These customers averaged 14 orders, but their last purchase was about 9 months ago.

## 5. Retention (cohorts)
![Cohorts](images/05_cohort_retention.png)

- About **38%** of new customers buy again in month 1, and about **34%** are still active in month 12.
- Retention stays roughly flat after month 1. Customers who come back once tend to stay.

**Recommendation:** focus on the **first 30 days**. A welcome series and a second-order coupon have the biggest impact.

## 6. Churn prediction
![Churn model](images/06_churn_model.png)

- Model: logistic regression trained on features as of 1 Oct 2025, predicting "no purchase in Oct–Dec 2025".
- Churn rate in the training population: **21.4%**. Test **ROC-AUC: 0.73**. It catches **77% of churners** at the 0.5 threshold.
- **The strongest signal is falling recent activity.** Customers whose orders in the last 3 months dropped are the most likely to leave. Long recency also increases risk.
- **460 active customers are scored High risk.** They spent ₹13.9 L in the last 12 months.

**Recommendation:** send the High-risk list (it's in the `customer_analytics` table) to CRM every week for retention offers. Measure the result with a holdout group, as in section 7.

## 7. Campaign A/B test: "Festive Early Access" (Sept 2025)
![AB test](images/07_ab_test.png)

| | Control | Treatment |
|---|---|---|
| Customers | 1,502 | 1,628 |
| Purchased within 30 days | 19.7% | **23.8%** |
| Revenue per customer | ₹550 | **₹687** |

- Lift: **+4.1 pp** (+21% relative). 95% CI: **+1.2 to +7.0 pp**. z = 2.79, **p = 0.005**, which is significant at α = 0.05.
- Revenue per customer is also significantly higher (Welch t-test, p = 0.02).
- **Incremental revenue** is about (₹687 − ₹550) × 1,628 ≈ **₹2.2 L**.
- Caveat: with this sample size, the smallest lift the test could reliably detect was about 4 pp. The observed lift is only just above that, so a repeat test is worth running before scaling up.

**Recommendation:** roll the campaign out to all active customers before the festive season, and keep a 10% holdout to keep measuring.

## 8. Forecast: Q1 2026
![Forecast](images/08_forecast.png)

- Two models were compared on a back-test (Jul–Dec 2025): regression had **13.6%** MAPE, and seasonal-naive × recent growth had **12.9%** MAPE. The simpler model won.
- **Q1-2026 forecast: ₹97.4 L** (Jan ₹32.8 L, Feb ₹28.5 L, Mar ₹36.1 L). That's **+11.6%** vs Q1-2025, consistent with the slowing growth trend.
- The 95% range is roughly ±16% per month. Plan budgets on the base case and staffing on the upper bound.

---

## Limitations
- The data is synthetic. The patterns are realistic, but the numbers aren't from a real company.
- Return/cancel reasons, marketing spend and competitor data are not available, so causes are inferred.
- The churn model is a baseline. Gradient boosting or better features (browsing, complaints) would likely improve the AUC.
