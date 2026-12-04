-- Grano de fact_sales: un pedido de un producto.
CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY, full_date DATE, year INTEGER,
    quarter INTEGER, month INTEGER, year_month VARCHAR
);
INSERT INTO dim_date
SELECT DISTINCT CAST(strftime(order_date, '%Y%m%d') AS INTEGER) AS date_key,
       order_date AS full_date, year(order_date) AS year,
       quarter(order_date) AS quarter, month(order_date) AS month,
       strftime(order_date, '%Y-%m') AS year_month
FROM staging_orders;

CREATE TABLE dim_region (region_key INTEGER PRIMARY KEY, region_name VARCHAR);
INSERT INTO dim_region
SELECT CAST(row_number() OVER (ORDER BY region) AS INTEGER) AS region_key,
       region AS region_name
FROM (SELECT DISTINCT region FROM staging_orders);

CREATE TABLE dim_product (product_id VARCHAR PRIMARY KEY, product_name VARCHAR, category VARCHAR);
INSERT INTO dim_product
SELECT DISTINCT product_id, product_name, category FROM staging_orders;

CREATE TABLE fact_sales (
    order_id VARCHAR PRIMARY KEY,
    date_key INTEGER REFERENCES dim_date(date_key),
    region_key INTEGER REFERENCES dim_region(region_key),
    product_id VARCHAR REFERENCES dim_product(product_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    revenue_cents BIGINT NOT NULL CHECK (revenue_cents > 0)
);
INSERT INTO fact_sales
SELECT s.order_id, CAST(strftime(s.order_date, '%Y%m%d') AS INTEGER),
       r.region_key, s.product_id, s.quantity,
       CAST(s.quantity AS BIGINT) * s.unit_price_cents
FROM staging_orders s JOIN dim_region r ON s.region = r.region_name;

CREATE VIEW sales AS
SELECT f.order_id, d.year, d.quarter, d.year_month AS month,
       r.region_name AS region, p.product_name, p.category,
       f.quantity, f.revenue_cents
FROM fact_sales f
JOIN dim_date d USING (date_key)
JOIN dim_region r USING (region_key)
JOIN dim_product p USING (product_id);
