import csv, json, sqlite3, unittest
from pathlib import Path
from analytics import make_raw, clean, ROOT

class RetailTests(unittest.TestCase):
    def test_cleaning(self):
        raw=make_raw()
        rows,rejects=clean(raw)
        self.assertEqual(len(raw),len(rows)+len(rejects))
        self.assertEqual(len(rejects),26)
        self.assertEqual(len({r['line_id'] for r in rows}),len(rows))
        self.assertTrue(all(r['quantity']>0 for r in rows))
        self.assertTrue(all(0<=r['discount_percent']<=100 for r in rows))
        self.assertEqual(raw,make_raw())

    def test_database_reconciliation(self):
        rows,_=clean(make_raw())
        with sqlite3.connect(ROOT/'outputs/retail.sqlite') as con:
            count,revenue,profit,orders,customers=con.execute(
                'SELECT COUNT(*),SUM(revenue_paise),SUM(profit_paise),COUNT(DISTINCT order_id),COUNT(DISTINCT customer_id) FROM sales'
            ).fetchone()
        self.assertEqual(count,len(rows))
        self.assertEqual(revenue,sum(r['revenue_paise'] for r in rows))
        self.assertEqual(profit,sum(r['profit_paise'] for r in rows))
        self.assertEqual(orders,len({r['order_id'] for r in rows}))
        self.assertEqual(customers,len({r['customer_id'] for r in rows}))

    def test_cohorts_rfm_and_discounts(self):
        with sqlite3.connect(ROOT/'outputs/retail.sqlite') as con:
            from analytics import QUERIES
            con.row_factory=sqlite3.Row
            cohorts=list(con.execute(QUERIES['cohort_retention']))
            rfm=list(con.execute(QUERIES['rfm_customers']))
            discounts=list(con.execute(QUERIES['discount_profitability']))
            all_customers=con.execute('SELECT COUNT(DISTINCT customer_id) FROM sales').fetchone()[0]
            self.assertTrue(all(r['retention_percent']==100 for r in cohorts if r['month_offset']==0))
            self.assertEqual(sum(r['cohort_customers'] for r in cohorts if r['month_offset']==0),all_customers)
            self.assertTrue(all(0<=r['retention_percent']<=100 for r in cohorts))
            self.assertEqual(len(rfm),all_customers)
            self.assertTrue(all(r['frequency']>=3 and r['recency_days']>90 for r in rfm if r['segment']=='At-risk repeat'))
            self.assertAlmostEqual(sum(r['revenue_inr'] for r in discounts),con.execute('SELECT SUM(revenue_paise)/100.0 FROM sales').fetchone()[0])

    def test_dashboard_data(self):
        html=(ROOT/'dashboard.html').read_text()
        payload=html.split('const rows=',1)[1].split(';\n',1)[0]
        rows=json.loads(payload)
        audit=json.loads((ROOT/'outputs/audit.json').read_text())
        self.assertEqual(len(rows),audit['accepted_lines'])
        self.assertAlmostEqual(sum(r[8] for r in rows)/100,audit['kpis']['revenue_inr'])
        self.assertAlmostEqual(sum(r[9] for r in rows)/100,audit['kpis']['profit_inr'])

if __name__=='__main__': unittest.main()
