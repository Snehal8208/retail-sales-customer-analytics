# Findings | Synthetic retail demonstration

- ₹4,637,372.85 net revenue across 1,800 orders and 508 unique purchasing customers.
- ₹1,651,722.85 gross profit; 35.62% gross margin; ₹2,576.32 average order value.
- Electronics was the largest category by revenue (₹1,448,935.75); Cookware set was the highest-revenue product.
- West led regional revenue (₹1,731,915.90).
- 2025-11 had the largest monthly revenue (₹651,185.05).
- 55 of 508 purchasing customers bought only once. In a real business, investigate cohort retention and test a re-engagement campaign.
- **Discount profitability:** 0% discount lines had 40.44% gross margin versus 24.76% for 20% discount lines. This is a descriptive comparison, not evidence that the discount caused sales growth. Test lift and incremental profit in a controlled experiment before deepening discounts.
- **Retention:** Weighted next-month retention among cohorts with a full observed next month was 24.6%. Compare cohorts at common ages, never treat unobserved future cells as zero retention.
- **RFM:** 55 at-risk repeat customers (3+ orders, over 90 days since their last purchase at 2026-01-01) contributed ₹531,393.85 historically. Prioritize this segment for a reactivation test; measure incremental retained revenue and margin against a holdout.
- Data quality: 2688 raw lines, 2662 accepted and 26 rejected (duplicate or invalid). Rejection log retained.

All figures describe generated practice data, not actual retail sales. Seasonality and regional distributions were built into the simulation, so this analysis demonstrates method, not causal business evidence.
