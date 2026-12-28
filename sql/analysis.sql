-- kpis
SELECT COUNT(DISTINCT order_id) AS orders, COUNT(DISTINCT customer_id) AS customers,
 SUM(quantity) AS units, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr,
 ROUND(100.0*SUM(profit_paise)/NULLIF(SUM(revenue_paise),0),2) AS margin_percent,
 ROUND(SUM(revenue_paise)/100.0/NULLIF(COUNT(DISTINCT order_id),0),2) AS avg_order_inr
 FROM sales;

-- monthly_sales
SELECT substr(order_date,1,7) AS month, COUNT(DISTINCT order_id) AS orders,
 SUM(revenue_paise)/100.0 AS revenue_inr, SUM(profit_paise)/100.0 AS profit_inr
 FROM sales GROUP BY month ORDER BY month;

-- category_sales
SELECT category, SUM(quantity) AS units, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr FROM sales GROUP BY category ORDER BY revenue_inr DESC;

-- regional_sales
SELECT region, COUNT(DISTINCT order_id) AS orders, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr FROM sales GROUP BY region ORDER BY revenue_inr DESC;

-- channel_sales
SELECT channel, COUNT(DISTINCT order_id) AS orders, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr FROM sales GROUP BY channel ORDER BY revenue_inr DESC;

-- top_products
SELECT product, category, SUM(quantity) AS units, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr FROM sales GROUP BY product,category ORDER BY revenue_inr DESC;

-- customer_segments
WITH c AS (SELECT customer_id, COUNT(DISTINCT order_id) AS orders,
 SUM(revenue_paise)/100.0 AS revenue_inr FROM sales GROUP BY customer_id)
 SELECT CASE WHEN orders=1 THEN 'One-time' WHEN orders<=3 THEN 'Repeat (2–3)' ELSE 'Loyal (4+)' END AS segment,
 COUNT(*) AS customers, ROUND(SUM(revenue_inr),2) AS revenue_inr
 FROM c GROUP BY segment ORDER BY customers DESC;

-- discount_profitability
SELECT discount_percent, COUNT(*) AS lines,
 SUM(quantity) AS units, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr,
 ROUND(100.0*SUM(profit_paise)/NULLIF(SUM(revenue_paise),0),2) AS margin_percent
 FROM sales GROUP BY discount_percent ORDER BY discount_percent;

-- cohort_retention
WITH first_purchase AS (
 SELECT customer_id, MIN(substr(order_date,1,7)) AS cohort FROM sales GROUP BY customer_id
), activity AS (
 SELECT DISTINCT f.cohort, s.customer_id, substr(s.order_date,1,7) AS activity_month
 FROM sales s JOIN first_purchase f USING(customer_id)
), cohort_size AS (
 SELECT cohort, COUNT(*) AS customers FROM first_purchase GROUP BY cohort
), offsets(n) AS (SELECT 0 UNION ALL SELECT n+1 FROM offsets WHERE n<11),
 calendar AS (
 SELECT cohort, customers, n AS month_offset,
 strftime('%Y-%m',date(cohort||'-01',printf('+%d months',n))) AS activity_month
 FROM cohort_size CROSS JOIN offsets
)
SELECT c.cohort, c.month_offset, c.customers AS cohort_customers,
 COUNT(a.customer_id) AS active_customers,
 ROUND(100.0*COUNT(a.customer_id)/c.customers,1) AS retention_percent
 FROM calendar c LEFT JOIN activity a
 ON c.cohort=a.cohort AND c.activity_month=a.activity_month
 WHERE c.activity_month<='2025-12'
 GROUP BY c.cohort,c.month_offset,c.customers
 ORDER BY c.cohort,c.month_offset;

-- rfm_customers
WITH r AS (
 SELECT customer_id, CAST(julianday('2026-01-01')-julianday(MAX(order_date)) AS INTEGER) AS recency_days,
 COUNT(DISTINCT order_id) AS frequency, ROUND(SUM(revenue_paise)/100.0,2) AS monetary_inr
 FROM sales GROUP BY customer_id
)
SELECT *, CASE
 WHEN recency_days<=60 AND frequency>=4 THEN 'Active loyal'
 WHEN recency_days>90 AND frequency>=3 THEN 'At-risk repeat'
 WHEN frequency=1 THEN 'One-time buyer'
 ELSE 'Other repeat' END AS segment
 FROM r ORDER BY monetary_inr DESC;
