# Retail Sales & Customer Analytics

**Portfolio project for Snehal Gulhane | MCA graduate | Retail analytics demonstration**

![Retail analytics overview, derived from synthetic data](retail-analytics-preview.svg)

[Explore findings](outputs/findings.md) · [SQL queries](sql/analysis.sql) · [Excel workbook](outputs/retail_summary.xlsx) · [Download complete project](Snehal_Gulhane_Retail_Sales_Analytics.zip)

### Key findings (synthetic data)

| Revenue | Orders | Customers | Gross margin |
|---:|---:|---:|---:|
| ₹46.37 lakh | 1,800 | 508 | 35.62% |

Margin fell from 40.44% at 0% discount to 24.76% at 20% discount. Next-month cohort retention was 24.6%; 55 at-risk repeat customers had ₹5.31 lakh of historic revenue. These findings suggest controlled tests, not causal claims.

A reproducible end-to-end analytics project for a fictional Indian retailer. It demonstrates how to turn imperfect transaction data into validated KPIs, SQL reports, customer group summaries, and an interactive dashboard.

> All transactions are **synthetic** and reproducibly generated for learning. No customer personally identifiable information or real sales results are included. This is an AI-assisted portfolio project: run the pipeline, understand the methodology and explain your own learning before describing the work in an interview.

## Dashboard

Open [dashboard.html](dashboard.html) in your browser. It is a self-contained interactive HTML file and works offline without installing a web server. Filter by month range, region, category and order channel. Revenue, gross profit, orders, customers, average order value and the charts update together.

## Business questions

- How much net revenue and gross profit did the retailer generate?
- Which month, region, category and product contributed most revenue?
- What is the sales channel mix?
- How many customers purchased once, twice or three times, or four or more times?
- Which discount tiers erode gross margin, and should the business test promotion depth?
- What are next-month retention rates for first-observed purchase cohorts?
- Which previously repeat customers have not ordered for more than 90 days, and could benefit from a controlled reactivation campaign?
- What happens when duplicate rows and invalid values are excluded?

## Run locally

Requires Python 3.10 or later. No packages are needed for the main pipeline.

```bash
python analytics.py
python -m unittest discover -s tests -v
```

Optional Excel output:

```bash
python -m pip install -r requirements.txt
python analytics.py
```

Open `dashboard.html` directly and `outputs/retail_summary.xlsx` if created. All summary tables are also available in CSV form. To run a custom seed, use `python analytics.py --seed 123`; the included tests expect the default seed 42, so rerun without a flag before tests.

## Project structure

| Item | Purpose |
|---|---|
| `analytics.py` | Generate, clean, validate, aggregate and export data |
| `data/retail_raw.csv` | Synthetic sales lines with intentional quality issues |
| `outputs/retail_cleaned.csv` | Accepted transaction lines (integer paise for money) |
| `outputs/rejected_rows.csv` | Rejection audit with reason |
| `outputs/retail.sqlite` | SQLite database |
| `sql/schema.sql`, `sql/analysis.sql` | Database schema and ten independently executable queries |
| `outputs/*.csv` | KPI, monthly, product, category, regional, channel and customer reports |
| `outputs/retail_summary.xlsx` | Optional Excel summary workbook |
| `outputs/findings.md` | Actual findings from the generated data |
| `outputs/audit.json` | Reconciliation and cleaning counts |
| `dashboard.html` | Portable interactive dashboard |
| `dashboard_template.html` | Dashboard source with data placeholder |
| `tests/test_analytics.py` | Automated cleaning, SQL and dashboard reconciliation checks |

## Workflow and definitions

1. Generate 1,800 fictional orders in 2025 with repeated anonymous customer IDs, 4 regions, 4 categories, 12 products, and Online/Store channels. The default seed fixes the data.
2. Introduce deliberate duplicate lines, malformed dates, invalid prices and discount/quantity values. Trim and normalize region values; reject invalid lines and retain a rejection log.
3. Convert prices and costs to integer paise. Calculate net revenue after discount and gross profit. Load accepted lines into SQLite with a unique line ID and indexes.
4. Use SQL grouping, distinct counts, a common-table expression (CTE) and CASE segmentation to produce report tables. Export CSVs, optionally Excel, then generate the dashboard from data.
5. Test the pipeline against reconciliation totals from independent Python/SQLite calculations.

A customer may make multiple orders, and an order may contain multiple lines. Therefore distinct order and customer counts are not the same as row counts. Money is in INR; stored as paise to avoid floating-point reconciliation errors. Net revenue = quantity × unit price × (1 − discount percent/100). Gross profit = net revenue − quantity × unit cost. Gross margin is gross profit / net revenue, not net profit (operating expenses excluded). Average order value is filtered revenue / filtered distinct orders.

## Data dictionary

| Raw field | Definition |
|---|---|
| line_id | Unique line identifier |
| order_id | Order identifier, may repeat over product lines |
| order_date | ISO calendar date |
| customer_id | Anonymous simulated customer identifier |
| region, channel | Market region and sales channel |
| category, product | Product classification and item |
| quantity | Positive integer units |
| unit_price_inr, unit_cost_inr | Price and direct cost per unit, rupees |
| discount_percent | 0–100 integer percentage |
| revenue_paise, profit_paise | Derived financial values in cleaned table, integer paise |

## Decision layers: retention and profitability

The SQL cohort report follows customers by their first **observed** order month; M0 is 100%, M1 is next-month activity, and future unseen months are omitted, not treated as zero. It counts all customers who make at least one purchase in the activity month, even if they skipped the preceding month. Cohort and RFM dashboard panels stay fixed to the full year so filters do not redefine customer acquisition or artificially inflate recency.

RFM stands for Recency (days since last order on 1 Jan 2026), Frequency (distinct annual orders), Monetary value (annual net revenue). The practice segments are interpretable rather than optimized: active loyal ≤60 days and 4+ orders; at-risk repeat >90 days and 3+ orders; one-time exactly one order; other repeat remaining. The discount analysis compares observed gross margins by discount level, but this synthetic data has no causal attribution. Any offer or pricing recommendation needs a controlled experiment and cost-benefit analysis.

## Explore and explain

Read [findings.md](outputs/findings.md). For interviews, be ready to explain why you used `COUNT(DISTINCT order_id)`, how you rejected invalid rows, why paise are integers, how the customer CTE works and how dashboard KPIs reconcile to SQL.

Possible next steps: add a genuinely sourced public dataset with license, add profit by cohort and month, validate returns, include operating costs, build a Power BI report using the provided CSV. The distributions and seasonality are deliberately simulated; do not interpret them as evidence of actual market demand.
