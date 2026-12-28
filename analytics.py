"""Reproducible retail analytics demo. Python 3.10+, no third-party dependencies."""
from __future__ import annotations
import argparse
import csv
import json
import random
import sqlite3
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = ("line_id", "order_id", "order_date", "customer_id", "region",
          "channel", "category", "product", "quantity", "unit_price_inr",
          "unit_cost_inr", "discount_percent")
PRODUCTS = {
    "Home & Living": [("Storage basket", 599, 340), ("Desk lamp", 1299, 790),
                      ("Cookware set", 2299, 1300)],
    "Electronics": [("Wireless mouse", 899, 620), ("Headphones", 2499, 1675),
                    ("USB hub", 1199, 800)],
    "Fashion": [("Cotton shirt", 999, 520), ("Sneakers", 1799, 1110),
                ("Backpack", 1499, 840)],
    "Beauty": [("Skin care kit", 1199, 620), ("Shampoo", 349, 170),
               ("Body lotion", 499, 230)],
}
REGIONS = ["West", "North", "South", "East"]
CHANNELS = ["Online", "Store"]

def write_csv(path: Path, rows: list[dict], fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def make_raw(seed=42, orders=1800):
    """Simulate a fictional Indian retailer. Introduce documented errors for ETL."""
    rng = random.Random(seed)
    customers = [(f"C{i:04}", rng.choices(REGIONS, [34, 26, 25, 15])[0])
                 for i in range(1, 541)]
    rows = []
    line = 0
    months = [rng.choices(range(1, 13), [7,6,7,7,7,7,8,8,8,13,14,12])[0]
              for _ in range(orders)]
    for i, month in enumerate(sorted(months), 1):
        customer, region = rng.choice(customers)
        order_date = str(date(2025, month, rng.randint(1, 28)))
        channel = rng.choices(CHANNELS, [58, 42])[0]
        for _ in range(rng.choices([1,2,3], [60,32,8])[0]):
            line += 1
            category = rng.choices(list(PRODUCTS), [28,28,26,18])[0]
            product, price, cost = rng.choice(PRODUCTS[category])
            discount = rng.choices([0,5,10,15,20], [40,18,20,14,8])[0]
            rows.append(dict(zip(FIELDS, [
                f"L{line:05}", f"O{i:05}", order_date, customer, region, channel,
                category, product, rng.choices([1,2,3,4], [70,20,8,2])[0],
                price, cost, discount])))
    # Whitespace and capitalization differences are recoverable.
    for row in rows[::57]:
        row["region"] = f' {row["region"].lower()} '
    # These are additional deliberately invalid records, not genuine transactions.
    for idx, field, value in [(1,"quantity",0),(2,"order_date","2025-02-31"),
                              (3,"unit_price_inr","unknown"),(4,"discount_percent",120),
                              (5,"customer_id",""),(6,"unit_cost_inr",-20)]:
        bad = rows[idx].copy()
        bad["line_id"] = f"BAD{idx:02}"
        bad[field] = value
        rows.append(bad)
    rows.extend(row.copy() for row in rows[20:40])
    return rows

def cents(s):
    n = Decimal(str(s))
    if not n.is_finite() or n < 0 or n != n.quantize(Decimal("0.01")):
        raise ValueError("invalid money")
    return int(n * 100)

def clean(rows):
    valid, rejects, seen = [], [], set()
    for r in rows:
        try:
            line_id = str(r["line_id"]).strip()
            if not line_id: raise ValueError("missing line ID")
            order_id = str(r["order_id"]).strip()
            customer = str(r["customer_id"]).strip()
            if not order_id or not customer: raise ValueError("missing order/customer")
            day = date.fromisoformat(str(r["order_date"]).strip())
            if day.year != 2025: raise ValueError("date outside exercise scope")
            region = str(r["region"]).strip().title()
            channel = str(r["channel"]).strip().title()
            category = str(r["category"]).strip()
            product = str(r["product"]).strip()
            if region not in REGIONS or channel not in CHANNELS or category not in PRODUCTS:
                raise ValueError("unknown dimension")
            if product not in [p[0] for p in PRODUCTS[category]]: raise ValueError("unknown product")
            qty = int(r["quantity"]); discount = int(r["discount_percent"])
            price = cents(r["unit_price_inr"]); cost = cents(r["unit_cost_inr"])
            if qty <= 0 or price <= 0 or not 0 <= discount <= 100:
                raise ValueError("invalid quantity, price or discount")
            if line_id in seen: raise ValueError("duplicate line ID")
            # Integer paise, half-up rounding to avoid floating-point reconciliation errors.
            revenue = (qty * price * (100-discount) + 50) // 100
            profit = revenue - qty * cost
            valid.append(dict(line_id=line_id,order_id=order_id,order_date=str(day),
                customer_id=customer,region=region,channel=channel,category=category,
                product=product,quantity=qty,unit_price_paise=price,unit_cost_paise=cost,
                discount_percent=discount,revenue_paise=revenue,profit_paise=profit))
            seen.add(line_id)
        except (ValueError, TypeError, InvalidOperation, KeyError, OverflowError) as exc:
            rejects.append(dict(line_id=r.get("line_id",""),reason=str(exc)))
    return valid, rejects

SCHEMA = """CREATE TABLE sales (
 line_id TEXT PRIMARY KEY, order_id TEXT NOT NULL, order_date TEXT NOT NULL,
 customer_id TEXT NOT NULL, region TEXT NOT NULL, channel TEXT NOT NULL,
 category TEXT NOT NULL, product TEXT NOT NULL, quantity INTEGER NOT NULL,
 unit_price_paise INTEGER NOT NULL, unit_cost_paise INTEGER NOT NULL,
 discount_percent INTEGER NOT NULL, revenue_paise INTEGER NOT NULL,
 profit_paise INTEGER NOT NULL
);
CREATE INDEX idx_sales_date ON sales(order_date);
CREATE INDEX idx_sales_dims ON sales(region, category);
CREATE INDEX idx_sales_customer ON sales(customer_id);"""

QUERIES = {
"kpis": """SELECT COUNT(DISTINCT order_id) AS orders, COUNT(DISTINCT customer_id) AS customers,
 SUM(quantity) AS units, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr,
 ROUND(100.0*SUM(profit_paise)/NULLIF(SUM(revenue_paise),0),2) AS margin_percent,
 ROUND(SUM(revenue_paise)/100.0/NULLIF(COUNT(DISTINCT order_id),0),2) AS avg_order_inr
 FROM sales""",
"monthly_sales": """SELECT substr(order_date,1,7) AS month, COUNT(DISTINCT order_id) AS orders,
 SUM(revenue_paise)/100.0 AS revenue_inr, SUM(profit_paise)/100.0 AS profit_inr
 FROM sales GROUP BY month ORDER BY month""",
"category_sales": """SELECT category, SUM(quantity) AS units, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr FROM sales GROUP BY category ORDER BY revenue_inr DESC""",
"regional_sales": """SELECT region, COUNT(DISTINCT order_id) AS orders, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr FROM sales GROUP BY region ORDER BY revenue_inr DESC""",
"channel_sales": """SELECT channel, COUNT(DISTINCT order_id) AS orders, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr FROM sales GROUP BY channel ORDER BY revenue_inr DESC""",
"top_products": """SELECT product, category, SUM(quantity) AS units, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr FROM sales GROUP BY product,category ORDER BY revenue_inr DESC""",
"customer_segments": """WITH c AS (SELECT customer_id, COUNT(DISTINCT order_id) AS orders,
 SUM(revenue_paise)/100.0 AS revenue_inr FROM sales GROUP BY customer_id)
 SELECT CASE WHEN orders=1 THEN 'One-time' WHEN orders<=3 THEN 'Repeat (2–3)' ELSE 'Loyal (4+)' END AS segment,
 COUNT(*) AS customers, ROUND(SUM(revenue_inr),2) AS revenue_inr
 FROM c GROUP BY segment ORDER BY customers DESC"""
}

# Profitability is measured per purchase line by discount tier. Cohorts use each
# customer's first observed month, not an assumed lifetime acquisition date.
QUERIES["discount_profitability"] = """SELECT discount_percent, COUNT(*) AS lines,
 SUM(quantity) AS units, SUM(revenue_paise)/100.0 AS revenue_inr,
 SUM(profit_paise)/100.0 AS profit_inr,
 ROUND(100.0*SUM(profit_paise)/NULLIF(SUM(revenue_paise),0),2) AS margin_percent
 FROM sales GROUP BY discount_percent ORDER BY discount_percent"""
QUERIES["cohort_retention"] = """WITH first_purchase AS (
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
 ORDER BY c.cohort,c.month_offset"""
QUERIES["rfm_customers"] = """WITH r AS (
 SELECT customer_id, CAST(julianday('2026-01-01')-julianday(MAX(order_date)) AS INTEGER) AS recency_days,
 COUNT(DISTINCT order_id) AS frequency, ROUND(SUM(revenue_paise)/100.0,2) AS monetary_inr
 FROM sales GROUP BY customer_id
)
SELECT *, CASE
 WHEN recency_days<=60 AND frequency>=4 THEN 'Active loyal'
 WHEN recency_days>90 AND frequency>=3 THEN 'At-risk repeat'
 WHEN frequency=1 THEN 'One-time buyer'
 ELSE 'Other repeat' END AS segment
 FROM r ORDER BY monetary_inr DESC"""

def run_sql(cleaned, out):
    db = out / "retail.sqlite"
    # Build a fresh database, never append stale records.
    if db.exists(): db.unlink()
    with sqlite3.connect(db) as con:
        con.executescript(SCHEMA)
        con.executemany("INSERT INTO sales VALUES (" + ",".join("?" for _ in cleaned[0]) + ")",
                       [tuple(row.values()) for row in cleaned])
        con.row_factory = sqlite3.Row
        result = {name:[dict(row) for row in con.execute(query)] for name,query in QUERIES.items()}
    for name, rows in result.items():
        write_csv(out / f"{name}.csv", rows)
    return result

def write_excel(result, out):
    """Optional convenience workbook; CSV outputs are always produced."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
    except ImportError:
        return False
    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in result.items():
        ws = wb.create_sheet(name[:31])
        ws.append(list(rows[0]))
        for row in rows: ws.append(list(row.values()))
        for cell in ws[1]:
            cell.fill = PatternFill("solid", fgColor="143B50")
            cell.font = Font(color="FFFFFF", bold=True)
        ws.freeze_panes="A2"
        ws.auto_filter.ref = ws.dimensions
        for i, col in enumerate(ws.columns, 1):
            ws.column_dimensions[get_column_letter(i)].width = max(16,min(36,max(len(str(c.value or "")) for c in col)+3))
        for row in list(ws.rows)[1:]:
            for c in row:
                if isinstance(c.value,(float,int)) and ("inr" in str(ws.cell(1,c.column).value)):
                    c.number_format = '#,##0.00'
    wb.save(out / "retail_summary.xlsx")
    return True

def pipeline(seed=42, root=ROOT):
    raw, out, sql = root/"data", root/"outputs", root/"sql"
    raw.mkdir(exist_ok=True, parents=True); out.mkdir(exist_ok=True); sql.mkdir(exist_ok=True)
    rows = make_raw(seed)
    write_csv(raw/"retail_raw.csv", rows, FIELDS)
    with (raw/"retail_raw.csv").open(encoding="utf-8") as f:
        cleaned, rejects = clean(list(csv.DictReader(f)))
    write_csv(out/"retail_cleaned.csv", cleaned)
    write_csv(out/"rejected_rows.csv", rejects, ["line_id","reason"])
    result = run_sql(cleaned,out)
    (sql/"analysis.sql").write_text("\n\n".join(f"-- {name}\n{query};" for name,query in QUERIES.items())+"\n",encoding="utf-8")
    (sql/"schema.sql").write_text(SCHEMA+"\n",encoding="utf-8")
    excel = write_excel(result,out)
    k = result["kpis"][0]
    top_cat, top_region, top_product = [result[x][0] for x in ("category_sales","regional_sales","top_products")]
    peak = max(result["monthly_sales"],key=lambda r:r["revenue_inr"])
    one_time = next((r["customers"] for r in result["customer_segments"] if r["segment"]=="One-time"),0)
    risks = [r for r in result["rfm_customers"] if r["segment"]=="At-risk repeat"]
    risk_value = sum(r["monetary_inr"] for r in risks)
    discount0 = result["discount_profitability"][0]
    discount20 = result["discount_profitability"][-1]
    month1 = [r for r in result["cohort_retention"] if r["month_offset"]==1]
    retention1 = 100*sum(r["active_customers"] for r in month1)/sum(r["cohort_customers"] for r in month1)
    insights = f"""# Findings | Synthetic retail demonstration

- ₹{k['revenue_inr']:,.2f} net revenue across {k['orders']:,} orders and {k['customers']:,} unique purchasing customers.
- ₹{k['profit_inr']:,.2f} gross profit; {k['margin_percent']:.2f}% gross margin; ₹{k['avg_order_inr']:,.2f} average order value.
- {top_cat['category']} was the largest category by revenue (₹{top_cat['revenue_inr']:,.2f}); {top_product['product']} was the highest-revenue product.
- {top_region['region']} led regional revenue (₹{top_region['revenue_inr']:,.2f}).
- {peak['month']} had the largest monthly revenue (₹{peak['revenue_inr']:,.2f}).
- {one_time} of {k['customers']} purchasing customers bought only once. In a real business, investigate cohort retention and test a re-engagement campaign.
- **Discount profitability:** 0% discount lines had {discount0['margin_percent']:.2f}% gross margin versus {discount20['margin_percent']:.2f}% for 20% discount lines. This is a descriptive comparison, not evidence that the discount caused sales growth. Test lift and incremental profit in a controlled experiment before deepening discounts.
- **Retention:** Weighted next-month retention among cohorts with a full observed next month was {retention1:.1f}%. Compare cohorts at common ages, never treat unobserved future cells as zero retention.
- **RFM:** {len(risks)} at-risk repeat customers (3+ orders, over 90 days since their last purchase at 2026-01-01) contributed ₹{risk_value:,.2f} historically. Prioritize this segment for a reactivation test; measure incremental retained revenue and margin against a holdout.
- Data quality: {len(rows)} raw lines, {len(cleaned)} accepted and {len(rejects)} rejected (duplicate or invalid). Rejection log retained.

All figures describe generated practice data, not actual retail sales. Seasonality and regional distributions were built into the simulation, so this analysis demonstrates method, not causal business evidence.
"""
    (out/"findings.md").write_text(insights,encoding="utf-8")
    audit={"seed":seed,"raw_lines":len(rows),"accepted_lines":len(cleaned),"rejected_lines":len(rejects),
           "rejection_reasons":dict(Counter(r["reason"] for r in rejects)),"excel_created":excel,"kpis":k}
    (out/"audit.json").write_text(json.dumps(audit,indent=2),encoding="utf-8")
    template=(root/"dashboard_template.html").read_text(encoding="utf-8")
    payload=[[r[key] for key in ("order_date","order_id","customer_id","region","category","channel","product","quantity","revenue_paise","profit_paise","discount_percent")] for r in cleaned]
    (root/"dashboard.html").write_text(template.replace("__SALES_DATA__",json.dumps(payload,separators=(",",":"))).replace("__COHORT_DATA__",json.dumps(result["cohort_retention"],separators=(",",":"))).replace("__RFM_DATA__",json.dumps(dict(Counter(r["segment"] for r in result["rfm_customers"])),separators=(",",":"))),encoding="utf-8")
    return audit

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",type=int,default=42)
    args=parser.parse_args()
    print(json.dumps(pipeline(args.seed),indent=2))
