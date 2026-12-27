"""Step 1 - CLEAN. Read raw Olist CSVs with polars, fix types, remove duplicates.
Every change is counted in a cleaning log so nothing is dropped silently."""
from __future__ import annotations
from pathlib import Path
import polars as pl
from pipeline.config import FILES

TS = "%Y-%m-%d %H:%M:%S"


def read_raw(raw_dir: Path) -> dict[str, pl.DataFrame]:
    missing = [f for f in FILES.values() if not (raw_dir / f).exists()]
    if missing:
        raise FileNotFoundError(f"Missing Olist files in {raw_dir}: {missing}")
    return {k: pl.read_csv(raw_dir / f, infer_schema_length=10000) for k, f in FILES.items()}


def clean(raw: dict[str, pl.DataFrame]) -> tuple[dict[str, pl.DataFrame], list[dict]]:
    log: list[dict] = []
    out: dict[str, pl.DataFrame] = {}

    def note(table, rule, before, after):
        log.append({"table": table, "rule": rule, "rows_before": before, "rows_after": after, "rows_changed": before - after})

    # orders: parse timestamps, standardise status
    o = raw["orders"]
    n0 = len(o)
    for c in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
              "order_delivered_customer_date", "order_estimated_delivery_date"]:
        o = o.with_columns(pl.col(c).str.strptime(pl.Datetime, TS, strict=False))
    o = o.with_columns(pl.col("order_status").str.to_lowercase().str.strip_chars())
    o = o.unique(subset=["order_id"], keep="first", maintain_order=True)
    note("orders", "dedupe on order_id", n0, len(o))
    out["orders"] = o

    # customers
    c = raw["customers"]; n0 = len(c)
    c = c.unique(subset=["customer_id"], keep="first", maintain_order=True)
    c = c.with_columns(pl.col("customer_state").str.to_uppercase().str.strip_chars(),
                       pl.col("customer_city").str.to_lowercase().str.strip_chars())
    note("customers", "dedupe on customer_id", n0, len(c))
    out["customers"] = c

    # items
    it = raw["order_items"]; n0 = len(it)
    it = it.with_columns(pl.col("shipping_limit_date").str.strptime(pl.Datetime, TS, strict=False))
    it = it.unique(subset=["order_id", "order_item_id"], keep="first", maintain_order=True)
    it = it.filter((pl.col("price") >= 0) & (pl.col("freight_value") >= 0))
    note("order_items", "dedupe on (order_id,order_item_id); drop negative price/freight", n0, len(it))
    out["order_items"] = it

    # payments
    p = raw["payments"]; n0 = len(p)
    p = p.unique(subset=["order_id", "payment_sequential"], keep="first", maintain_order=True).filter(pl.col("payment_value") >= 0)
    note("payments", "dedupe on (order_id,payment_sequential); drop negative value", n0, len(p))
    out["payments"] = p

    # reviews: Olist has repeated review_id values -> keep latest answer per review_id, then one review per order
    r = raw["reviews"]; n0 = len(r)
    r = r.with_columns(pl.col("review_creation_date").str.strptime(pl.Datetime, TS, strict=False),
                       pl.col("review_answer_timestamp").str.strptime(pl.Datetime, TS, strict=False))
    r = r.sort("review_answer_timestamp", "review_id", "review_score").unique(subset=["review_id", "order_id"], keep="last", maintain_order=True)
    note("reviews", "dedupe on (review_id, order_id), keep latest answer", n0, len(r))
    n1 = len(r)
    r = r.sort("review_answer_timestamp", "review_id", "review_score").unique(subset=["order_id"], keep="last", maintain_order=True)
    r = r.filter(pl.col("review_score").is_between(1, 5))
    note("reviews", "one review per order (latest); score must be 1-5", n1, len(r))
    out["reviews"] = r

    # products: add English category, label missing
    pr = raw["products"]; n0 = len(pr)
    pr = pr.unique(subset=["product_id"], keep="first", maintain_order=True).join(raw["category_translation"], on="product_category_name", how="left")
    pr = pr.with_columns(pl.col("product_category_name_english").fill_null("unknown"))
    note("products", "dedupe on product_id; map category to English; null -> 'unknown'", n0, len(pr))
    out["products"] = pr

    s = raw["sellers"]; n0 = len(s)
    s = s.unique(subset=["seller_id"], keep="first", maintain_order=True)
    note("sellers", "dedupe on seller_id", n0, len(s))
    out["sellers"] = s
    return out, log
