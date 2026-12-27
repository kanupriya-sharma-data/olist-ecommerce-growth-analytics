"""Central config. One place for paths, thresholds and the data-source switch."""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(os.environ.get("OLIST_RAW_DIR", ROOT / "data" / "raw"))
WAREHOUSE = Path(os.environ.get("OLIST_DB", ROOT / "data" / "warehouse.duckdb"))
EXPORT_DIR = ROOT / "app" / "data"
SQL_DIR = ROOT / "sql" / "duckdb"
LOG_DIR = ROOT / "logs"

# Row-count reconciliation tolerance between raw and cleaned tables (3%).
RECON_TOLERANCE = 0.03
# Payments vs items+freight tolerance per order (BRL).
PAYMENT_TOLERANCE = 1.0

# Files and their Olist table names. Names match the Kaggle download exactly.
FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}
