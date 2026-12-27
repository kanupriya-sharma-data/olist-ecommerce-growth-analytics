"""Step 2 - VALIDATE. Business-rule checks run BEFORE loading. Errors stop the pipeline."""
from __future__ import annotations
import polars as pl
from pipeline.config import RECON_TOLERANCE, PAYMENT_TOLERANCE


def _res(name, ok, detail, severity="error"):
    return {"check": name, "passed": bool(ok), "severity": severity, "detail": detail}


def validate(raw: dict[str, pl.DataFrame], clean: dict[str, pl.DataFrame]) -> list[dict]:
    R: list[dict] = []
    # 1. reconciliation: row counts raw vs clean within tolerance (3%)
    for t in ["orders", "customers", "order_items", "payments", "reviews", "products", "sellers"]:
        a, b = len(raw[t if t != "reviews" else "reviews"]), len(clean[t])
        drift = abs(a - b) / a if a else 0
        R.append(_res(f"reconcile_rows_{t}", drift <= RECON_TOLERANCE,
                      f"raw={a} clean={b} drift={drift:.2%} (limit {RECON_TOLERANCE:.0%})"))
    # 2. primary keys unique
    for t, keys in {"orders": ["order_id"], "customers": ["customer_id"], "products": ["product_id"],
                    "sellers": ["seller_id"], "order_items": ["order_id", "order_item_id"], "reviews": ["order_id"]}.items():
        d = clean[t].select(keys).is_duplicated().sum()
        R.append(_res(f"pk_unique_{t}", d == 0, f"duplicate keys={d}"))
    # 3. referential integrity
    def orphans(child, ck, parent, pk):
        return len(clean[child].join(clean[parent].select(pk).unique(), left_on=ck, right_on=pk, how="anti"))
    for child, ck, parent, pk in [("orders", "customer_id", "customers", "customer_id"),
                                  ("order_items", "order_id", "orders", "order_id"),
                                  ("order_items", "product_id", "products", "product_id"),
                                  ("order_items", "seller_id", "sellers", "seller_id"),
                                  ("payments", "order_id", "orders", "order_id"),
                                  ("reviews", "order_id", "orders", "order_id")]:
        n = orphans(child, ck, parent, pk)
        R.append(_res(f"fk_{child}.{ck}->{parent}", n == 0, f"orphan rows={n}"))
    # 4. date logic: delivered cannot precede purchase; approved cannot precede purchase
    o = clean["orders"]
    bad = o.filter(pl.col("order_delivered_customer_date") < pl.col("order_purchase_timestamp")).height
    R.append(_res("delivered_after_purchase", bad == 0, f"violations={bad}"))
    bad = o.filter(pl.col("order_approved_at") < pl.col("order_purchase_timestamp")).height
    R.append(_res("approved_after_purchase", bad == 0, f"violations={bad}"))
    # 5. delivered orders should have a delivered date (warn: real Olist has a handful)
    miss = o.filter((pl.col("order_status") == "delivered") & pl.col("order_delivered_customer_date").is_null()).height
    share = miss / max(1, o.filter(pl.col("order_status") == "delivered").height)
    R.append(_res("delivered_has_date", share < 0.01, f"missing={miss} ({share:.2%})", "warn"))
    # 6. payments reconcile to items + freight (warn: share of orders within tolerance)
    items = clean["order_items"].group_by("order_id").agg((pl.col("price") + pl.col("freight_value")).sum().alias("it"))
    pay = clean["payments"].group_by("order_id").agg(pl.col("payment_value").sum().alias("pv"))
    j = items.join(pay, on="order_id", how="inner").with_columns((pl.col("pv") - pl.col("it")).abs().alias("gap"))
    ok_share = (j["gap"] <= PAYMENT_TOLERANCE).mean()
    R.append(_res("payments_match_items", ok_share >= 0.97, f"{ok_share:.2%} of orders within BRL {PAYMENT_TOLERANCE}", "warn"))
    # 7. value ranges
    R.append(_res("review_score_range", clean["reviews"]["review_score"].is_between(1, 5).all(), "all scores in 1..5"))
    R.append(_res("price_positive", (clean["order_items"]["price"] > 0).all(), "all prices > 0"))
    # 8. no null keys
    nulls = sum(clean[t][c].null_count() for t, c in [("orders", "order_id"), ("orders", "customer_id"), ("customers", "customer_unique_id")])
    R.append(_res("no_null_keys", nulls == 0, f"null keys={nulls}"))
    return R


def failed_errors(results: list[dict]) -> list[dict]:
    return [r for r in results if not r["passed"] and r["severity"] == "error"]
