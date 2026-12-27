-- MySQL 8 version (UNTESTED in the build sandbox: run it locally in MySQL Workbench and compare
-- the output with app/data/cohort_retention.csv. Differences are a debugging exercise, not a failure).
-- 1) Load the 8 CSVs with Workbench "Table Data Import Wizard" into a schema called olist (raw_* tables).
-- 2) Then:
CREATE TABLE IF NOT EXISTS dim_customer AS
SELECT c.customer_unique_id, MIN(o.order_purchase_timestamp) AS first_purchase_ts, COUNT(*) AS lifetime_orders
FROM raw_customers c JOIN raw_orders o USING (customer_id) GROUP BY c.customer_unique_id;

-- Cohort retention (window functions need MySQL 8+)
WITH v AS (
  SELECT c.customer_unique_id, DATE_FORMAT(o.order_purchase_timestamp,'%Y-%m-01') AS purchase_month
  FROM raw_orders o JOIN raw_customers c USING (customer_id)
  WHERE o.order_status NOT IN ('canceled','unavailable')),
first AS (SELECT customer_unique_id, MIN(purchase_month) AS cohort_month FROM v GROUP BY 1),
act AS (SELECT DISTINCT f.cohort_month, v.customer_unique_id,
        TIMESTAMPDIFF(MONTH, f.cohort_month, v.purchase_month) AS month_index
        FROM v JOIN first f USING (customer_unique_id)),
sizes AS (SELECT cohort_month, COUNT(*) AS cohort_size FROM first GROUP BY 1)
SELECT a.cohort_month, a.month_index, COUNT(*) AS active_customers, s.cohort_size,
       ROUND(COUNT(*)/s.cohort_size,4) AS retention
FROM act a JOIN sizes s USING (cohort_month) GROUP BY a.cohort_month, a.month_index, s.cohort_size ORDER BY 1,2;
