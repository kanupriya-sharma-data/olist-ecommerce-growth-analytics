-- Each query is exported by pipeline/analysis.py to app/data/<name>.csv
-- "valid orders" = not canceled / unavailable.

-- name: monthly_kpis
WITH v AS (SELECT * FROM fact_orders WHERE order_status NOT IN ('canceled','unavailable'))
SELECT purchase_month AS month,
       count(*)                                         AS orders,
       count(DISTINCT customer_unique_id)               AS customers,
       round(sum(items_value),2)                        AS revenue,
       round(sum(freight_value),2)                      AS freight,
       round(sum(items_value)/count(*),2)               AS aov,
       round(avg(review_score),3)                       AS avg_review,
       round(avg(is_late),4)                            AS late_rate,
       round(sum(CASE WHEN customer_order_seq=1 THEN 1 ELSE 0 END)*1.0/count(*),4) AS new_customer_order_share
FROM v GROUP BY 1 ORDER BY 1;

-- name: cohort_retention
WITH v AS (SELECT customer_unique_id, purchase_month FROM fact_orders WHERE order_status NOT IN ('canceled','unavailable')),
first AS (SELECT customer_unique_id, min(purchase_month) AS cohort_month FROM v GROUP BY 1),
act AS (SELECT DISTINCT f.cohort_month, v.customer_unique_id,
               date_diff('month', f.cohort_month, v.purchase_month) AS month_index
        FROM v JOIN first f USING (customer_unique_id)),
sizes AS (SELECT cohort_month, count(*) AS cohort_size FROM first GROUP BY 1)
SELECT a.cohort_month, a.month_index, count(*) AS active_customers, s.cohort_size,
       round(count(*)*1.0/s.cohort_size,4) AS retention
FROM act a JOIN sizes s USING (cohort_month) GROUP BY a.cohort_month, a.month_index, s.cohort_size
ORDER BY 1,2;

-- name: rfm_segments
WITH v AS (SELECT * FROM fact_orders WHERE order_status NOT IN ('canceled','unavailable')),
ref AS (SELECT max(purchase_date) + 1 AS ref_date FROM v),
agg AS (SELECT customer_unique_id,
               date_diff('day', max(purchase_date), (SELECT ref_date FROM ref)) AS recency_days,
               count(*) AS frequency, round(sum(items_value),2) AS monetary
        FROM v GROUP BY 1),
sc AS (SELECT *,
        6 - ntile(5) OVER (ORDER BY recency_days, customer_unique_id)      AS r,
        least(frequency, 5)                             AS f,
        ntile(5) OVER (ORDER BY monetary, customer_unique_id)               AS m
       FROM agg)
SELECT customer_unique_id, recency_days, frequency, monetary, r, f, m,
       CASE WHEN frequency >= 2 AND r >= 4 THEN 'Champions'
            WHEN frequency >= 2 THEN 'Repeat - cooling'
            WHEN r >= 4 AND m >= 4 THEN 'New high-value'
            WHEN r >= 4 THEN 'New'
            WHEN m >= 4 THEN 'At risk - high value'
            WHEN r <= 2 THEN 'Lapsed'
            ELSE 'Occasional' END AS segment
FROM sc;

-- name: funnel
WITH o AS (SELECT * FROM fact_orders)
SELECT stage, orders, round(orders*1.0/first_value(orders) OVER (ORDER BY ord),4) AS pct_of_created, ord FROM (
  SELECT 1 AS ord, '1 Created'   AS stage, count(*) AS orders FROM o
  UNION ALL SELECT 2, '2 Approved',  count(*) FROM o WHERE order_approved_at IS NOT NULL
  UNION ALL SELECT 3, '3 Shipped',   count(*) FROM o WHERE shipped_ts IS NOT NULL
  UNION ALL SELECT 4, '4 Delivered', count(*) FROM o WHERE delivered_ts IS NOT NULL
  UNION ALL SELECT 5, '5 Reviewed',  count(*) FROM o WHERE review_score IS NOT NULL AND delivered_ts IS NOT NULL
) ORDER BY ord;

-- name: delivery_by_state
SELECT customer_state AS state, count(*) AS delivered_orders,
       round(avg(delivery_days),2) AS avg_delivery_days,
       round(avg(is_late),4) AS late_rate,
       round(avg(review_score),3) AS avg_review
FROM fact_orders WHERE delivered_ts IS NOT NULL GROUP BY 1 ORDER BY delivered_orders DESC, state;

-- name: review_by_lateness
SELECT CASE WHEN is_late=1 THEN 'Late' ELSE 'On time' END AS delivery, review_score, count(*) AS orders
FROM fact_orders WHERE delivered_ts IS NOT NULL AND review_score IS NOT NULL GROUP BY 1,2 ORDER BY 1,2;

-- name: category_performance
SELECT p.category, count(DISTINCT i.order_id) AS orders, round(sum(i.price),2) AS revenue,
       round(avg(f.review_score),3) AS avg_review, round(avg(f.is_late),4) AS late_rate
FROM fact_order_items i JOIN dim_product p USING (product_id) JOIN fact_orders f USING (order_id)
WHERE f.order_status NOT IN ('canceled','unavailable') GROUP BY 1 ORDER BY revenue DESC, category;

-- name: payment_mix
SELECT main_payment_type AS payment_type, count(*) AS orders, round(sum(payment_value),2) AS value,
       round(avg(payment_value),2) AS avg_value
FROM fact_orders WHERE payment_value IS NOT NULL AND order_status NOT IN ('canceled','unavailable') GROUP BY 1 ORDER BY orders DESC, payment_type;

-- name: repeat_by_first_order_lateness
WITH first AS (SELECT customer_unique_id, is_late FROM fact_orders WHERE customer_order_seq=1 AND delivered_ts IS NOT NULL),
repeat AS (SELECT customer_unique_id, 1 AS did_repeat FROM fact_orders WHERE customer_order_seq=2 GROUP BY 1)
SELECT CASE WHEN is_late=1 THEN 'First order late' ELSE 'First order on time' END AS first_order,
       count(*) AS customers, sum(coalesce(did_repeat,0)) AS repeaters,
       round(sum(coalesce(did_repeat,0))*1.0/count(*),5) AS repeat_rate
FROM first LEFT JOIN repeat USING (customer_unique_id) GROUP BY 1 ORDER BY 1;

-- name: seller_scorecard
SELECT i.seller_id, count(DISTINCT i.order_id) AS orders, round(sum(i.price),2) AS revenue,
       round(avg(f.review_score),3) AS avg_review, round(avg(f.is_late),4) AS late_rate
FROM fact_order_items i JOIN fact_orders f USING (order_id)
WHERE f.order_status NOT IN ('canceled','unavailable') GROUP BY 1 HAVING count(DISTINCT i.order_id) >= 20 ORDER BY revenue DESC, seller_id;
