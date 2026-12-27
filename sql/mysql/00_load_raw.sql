-- Load the raw Olist CSV files into MySQL 8, unchanged, as raw_* tables.
-- Before running: copy the CSV files into C:/ProgramData/MySQL/Uploads
-- (MySQL on this PC may only read files from that folder: SHOW VARIABLES LIKE 'secure_file_priv').
-- Safe to run again: each table is emptied before it is filled.

USE olist;

-- 1) Customers: one row per customer_id. The zip code is text, so that leading zeros are kept.
CREATE TABLE IF NOT EXISTS raw_customers (
  customer_id              CHAR(32)     NOT NULL PRIMARY KEY,
  customer_unique_id       CHAR(32)     NOT NULL,
  customer_zip_code_prefix CHAR(5),
  customer_city            VARCHAR(100),
  customer_state           CHAR(2)
);
TRUNCATE TABLE raw_customers;

LOAD DATA INFILE 'C:/ProgramData/MySQL/Uploads/olist_customers_dataset.csv'
INTO TABLE raw_customers
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n'
IGNORE 1 LINES;

-- 2) Orders: one row per order_id. Three dates can be blank in the file (for example, an order that was
--    never delivered). They are read into @variables first, so that a blank becomes NULL.
CREATE TABLE IF NOT EXISTS raw_orders (
  order_id                      CHAR(32)    NOT NULL PRIMARY KEY,
  customer_id                   CHAR(32)    NOT NULL,
  order_status                  VARCHAR(20) NOT NULL,
  order_purchase_timestamp      DATETIME    NOT NULL,
  order_approved_at             DATETIME,
  order_delivered_carrier_date  DATETIME,
  order_delivered_customer_date DATETIME,
  order_estimated_delivery_date DATETIME
);
TRUNCATE TABLE raw_orders;

LOAD DATA INFILE 'C:/ProgramData/MySQL/Uploads/olist_orders_dataset.csv'
INTO TABLE raw_orders
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(order_id, customer_id, order_status, order_purchase_timestamp, @approved, @carrier, @delivered, order_estimated_delivery_date)
SET order_approved_at             = NULLIF(@approved, ''),
    order_delivered_carrier_date  = NULLIF(@carrier, ''),
    order_delivered_customer_date = NULLIF(@delivered, '');

-- 3) Check: compare with the CSV files.
SELECT 'raw_customers' AS table_name, COUNT(*) AS rows_loaded, 99441 AS rows_expected FROM raw_customers
UNION ALL
SELECT 'raw_orders', COUNT(*), 99441 FROM raw_orders
UNION ALL
SELECT 'orders with no delivery date', COUNT(*), 2965 FROM raw_orders WHERE order_delivered_customer_date IS NULL;

-- Notes for the remaining tables:
--   * olist_order_reviews_dataset.csv and product_category_name_translation.csv end lines with '\r\n', not '\n'.
--   * Review comments can contain commas and line breaks inside quotes.
--   * The translation file starts with an invisible marker (BOM) in its header row, which IGNORE 1 LINES skips.
