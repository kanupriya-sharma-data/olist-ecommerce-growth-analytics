-- Star schema built from cleaned staging tables (DuckDB dialect).
-- Grain notes: dim_customer = one row per PERSON (customer_unique_id), NOT per customer_id
-- (Olist issues a new customer_id for every order - a classic trap for retention analysis).

CREATE OR REPLACE TABLE dim_customer AS
SELECT c.customer_unique_id,
       arg_max(c.customer_state, o.order_purchase_timestamp ORDER BY o.order_id) AS state,
       min(o.order_purchase_timestamp)                       AS first_purchase_ts,
       count(*)                                              AS lifetime_orders
FROM stg.customers c JOIN stg.orders o USING (customer_id)
GROUP BY c.customer_unique_id;

CREATE OR REPLACE TABLE dim_product AS
SELECT product_id, product_category_name_english AS category, product_weight_g, product_photos_qty
FROM stg.products;

CREATE OR REPLACE TABLE dim_seller AS
SELECT seller_id, seller_state AS state, seller_city AS city FROM stg.sellers;

CREATE OR REPLACE TABLE dim_date AS
SELECT d::DATE AS date_key, year(d) AS year, month(d) AS month, date_trunc('month', d)::DATE AS month_start,
       dayofweek(d) AS dow, strftime(d, '%a') AS dow_name, weekofyear(d) AS iso_week
FROM generate_series(DATE '2016-09-01', DATE '2018-12-31', INTERVAL 1 DAY) t(d);

CREATE OR REPLACE TABLE fact_order_items AS
SELECT i.order_id, i.order_item_id, i.product_id, i.seller_id, i.price, i.freight_value,
       o.order_purchase_timestamp::DATE AS date_key
FROM stg.order_items i JOIN stg.orders o USING (order_id);

CREATE OR REPLACE TABLE fact_orders AS
WITH items AS (
  SELECT order_id, count(*) AS n_items, sum(price) AS items_value, sum(freight_value) AS freight_value
  FROM stg.order_items GROUP BY order_id),
pay AS (
  SELECT order_id, sum(payment_value) AS payment_value,
         arg_max(payment_type, payment_value ORDER BY payment_sequential) AS main_payment_type
  FROM stg.payments GROUP BY order_id),
base AS (
  SELECT o.order_id, c.customer_unique_id, c.customer_state, o.order_status,
         o.order_purchase_timestamp AS purchase_ts, o.order_purchase_timestamp::DATE AS purchase_date,
         date_trunc('month', o.order_purchase_timestamp)::DATE AS purchase_month,
         o.order_approved_at, o.order_delivered_carrier_date AS shipped_ts,
         o.order_delivered_customer_date AS delivered_ts, o.order_estimated_delivery_date AS estimated_ts,
         coalesce(i.n_items,0) AS n_items, coalesce(i.items_value,0) AS items_value,
         coalesce(i.freight_value,0) AS freight_value, p.payment_value, p.main_payment_type,
         r.review_score
  FROM stg.orders o
  JOIN stg.customers c USING (customer_id)
  LEFT JOIN items i USING (order_id)
  LEFT JOIN pay p USING (order_id)
  LEFT JOIN stg.reviews r USING (order_id))
SELECT b.*,
       date_diff('hour', purchase_ts, delivered_ts) / 24.0               AS delivery_days,
       date_diff('hour', estimated_ts, delivered_ts) / 24.0              AS days_vs_estimate,
       CASE WHEN delivered_ts IS NULL THEN NULL WHEN delivered_ts > estimated_ts THEN 1 ELSE 0 END AS is_late,
       row_number() OVER (PARTITION BY customer_unique_id ORDER BY purchase_ts, order_id) AS customer_order_seq
FROM base b;
