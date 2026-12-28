CREATE TABLE sales (
 line_id TEXT PRIMARY KEY, order_id TEXT NOT NULL, order_date TEXT NOT NULL,
 customer_id TEXT NOT NULL, region TEXT NOT NULL, channel TEXT NOT NULL,
 category TEXT NOT NULL, product TEXT NOT NULL, quantity INTEGER NOT NULL,
 unit_price_paise INTEGER NOT NULL, unit_cost_paise INTEGER NOT NULL,
 discount_percent INTEGER NOT NULL, revenue_paise INTEGER NOT NULL,
 profit_paise INTEGER NOT NULL
);
CREATE INDEX idx_sales_date ON sales(order_date);
CREATE INDEX idx_sales_dims ON sales(region, category);
CREATE INDEX idx_sales_customer ON sales(customer_id);
