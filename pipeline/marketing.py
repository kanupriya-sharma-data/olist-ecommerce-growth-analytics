"""Step 7 - SYNTHETIC marketing layer. Olist has no ad spend, so channel + spend are SIMULATED
(seeded, reproducible) and labelled so everywhere. Real part: customers, revenue, repeat behaviour.
Assumptions are explicit in ASSUMPTIONS and shown in the portal."""
from __future__ import annotations
import numpy as np
from pipeline.load import qpl
import polars as pl

ASSUMPTIONS = {
    "channel_mix": {"Paid Social": .30, "Paid Search": .25, "Organic": .25, "Email/CRM": .08, "Affiliates": .12},
    "cac_per_new_customer_BRL": {"Paid Social": 38, "Paid Search": 45, "Organic": 0, "Email/CRM": 6, "Affiliates": 28},
    "gross_margin": 0.25,
    "note": "SYNTHETIC: channel assignment and CAC are invented for practice. Never present as real Olist spend.",
}


def build_marketing(con, seed: int = 42):
    rng = np.random.default_rng(seed)
    cust = qpl(con, """
      SELECT customer_unique_id, date_trunc('month', first_purchase_ts)::DATE AS month FROM dim_customer
      ORDER BY customer_unique_id""")
    ltv = qpl(con, """
      SELECT customer_unique_id, sum(items_value) AS revenue, count(*) AS orders
      FROM fact_orders WHERE order_status NOT IN ('canceled','unavailable') GROUP BY 1""")
    chans = list(ASSUMPTIONS["channel_mix"])
    probs = np.array(list(ASSUMPTIONS["channel_mix"].values())); probs = probs / probs.sum()
    cust = cust.with_columns(pl.Series("channel", rng.choice(chans, len(cust), p=probs)))
    cac = ASSUMPTIONS["cac_per_new_customer_BRL"]
    noise = rng.normal(1.0, 0.12, len(cust)).clip(.6, 1.4)
    cust = cust.with_columns(pl.Series("spend", [cac[c] * n for c, n in zip(cust["channel"], noise)]))
    j = cust.join(ltv, on="customer_unique_id", how="left").with_columns(pl.col("revenue").fill_null(0))
    gm = ASSUMPTIONS["gross_margin"]
    by_ch = j.group_by("channel").agg(
        pl.len().alias("new_customers"), pl.col("spend").sum().alias("spend"), pl.col("revenue").sum().alias("revenue"),
        pl.col("orders").mean().alias("avg_orders")).with_columns(
        (pl.col("spend") / pl.col("new_customers")).alias("cac"),
        (pl.col("revenue") / pl.col("spend").replace(0, None)).alias("roas"),
        (pl.col("revenue") / pl.col("new_customers") * gm).alias("ltv_gross_margin")).with_columns(
        (pl.col("ltv_gross_margin") / pl.col("cac").replace(0, None)).alias("ltv_to_cac")).sort("revenue", descending=True)
    by_month = j.group_by("month").agg(pl.len().alias("new_customers"), pl.col("spend").sum().alias("spend"),
                                       pl.col("revenue").sum().alias("revenue")).with_columns(
        (pl.col("spend") / pl.col("new_customers")).alias("blended_cac")).sort("month")
    # rounding removes tiny floating-point differences between runs
    return tuple(d.with_columns(pl.col(pl.Float64).round(4)) for d in (by_ch, by_month))
