"""Generate a SYNTHETIC dataset with the exact Olist file names and columns.

Purpose: lets the whole pipeline and portal run before (or without) the Kaggle download.
It is NOT real Olist data. Every output of the portal is labelled 'demo' when this is used.
Planted on purpose (so the analysis has something to find, like real life):
  * late delivery lowers review score and repeat-purchase probability
  * a few % of dirty rows (duplicate reviews, null timestamps) to exercise cleaning
Usage: python -m pipeline.make_demo_data --out data/raw --orders 30000 --seed 42
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import polars as pl
from pipeline.config import FILES

STATES = ["SP", "RJ", "MG", "RS", "PR", "SC", "BA", "DF", "GO", "PE", "CE", "ES"]
STATE_P = np.array([.42, .13, .12, .06, .06, .04, .035, .03, .025, .02, .02, .02])
STATE_P = STATE_P / STATE_P.sum()
CATS = {"cama_mesa_banho": "bed_bath_table", "beleza_saude": "health_beauty",
        "esporte_lazer": "sports_leisure", "informatica_acessorios": "computers_accessories",
        "moveis_decoracao": "furniture_decor", "utilidades_domesticas": "housewares",
        "relogios_presentes": "watches_gifts", "telefonia": "telephony",
        "automotivo": "auto", "brinquedos": "toys", "perfumaria": "perfumery",
        "cool_stuff": "cool_stuff"}
PAY = ["credit_card", "boleto", "voucher", "debit_card"]


def _hex(rng, n, prefix=""):
    return np.array([prefix + "".join(rng.choice(list("0123456789abcdef"), 32)) for _ in range(n)])


def generate(out: Path, n_orders: int = 30000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    out.mkdir(parents=True, exist_ok=True)

    n_unique = n_orders  # each order starts as its own person; ~3% are remapped to repeat buyers below
    unique_ids = _hex(rng, n_unique)
    unique_state = rng.choice(STATES, n_unique, p=STATE_P)

    # order -> customer_unique_id; repeat probability filled after lateness is known
    start, end = np.datetime64("2017-01-01"), np.datetime64("2018-08-31")
    span = (end - start).astype(int)
    # growth over time: weight later days more
    w = np.linspace(0.3, 1.0, span); w /= w.sum()
    days = rng.choice(span, n_orders, p=w)
    secs = rng.integers(0, 86400, n_orders)
    purchase = (start + days.astype("timedelta64[D]") + secs.astype("timedelta64[s]")).astype("datetime64[s]")

    # sellers/products
    n_sellers, n_products = 600, 4000
    seller_id = _hex(rng, n_sellers)
    seller_state = rng.choice(STATES, n_sellers, p=STATE_P)
    product_id = _hex(rng, n_products)
    cat_keys = np.array(list(CATS))
    cat_p = rng.dirichlet(np.ones(len(cat_keys)) * 2)
    prod_cat = rng.choice(cat_keys, n_products, p=cat_p)
    prod_price = np.exp(rng.normal(4.2, 0.8, n_products)).round(2).clip(5, 3000)

    # assign orders to customer_unique_id: first pass one per order slot, repeats later
    cust_idx = rng.permutation(n_unique)
    order_state = unique_state[cust_idx]

    # item counts, products
    n_items = rng.choice([1, 2, 3, 4], n_orders, p=[.88, .09, .02, .01])
    item_rows = []
    order_id = _hex(rng, n_orders)
    customer_id = _hex(rng, n_orders)  # Olist: one customer_id per order
    for i in range(n_orders):
        sell = rng.integers(0, n_sellers)
        for k in range(n_items[i]):
            p = rng.integers(0, n_products)
            price = float(prod_price[p] * rng.uniform(.9, 1.1))
            seller_i = sell if rng.random() < .8 else rng.integers(0, n_sellers)
            freight = round(float(rng.uniform(7, 15) + price * .03 + (0 if seller_state[seller_i] == order_state[i] else rng.uniform(3, 14))), 2)
            item_rows.append((order_id[i], k + 1, product_id[p], seller_id[seller_i],
                              round(price, 2), freight, seller_state[seller_i]))
    items = pl.DataFrame(item_rows, schema=["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value", "_sstate"], orient="row")

    # delivery timeline, driven by cross-state distance and noise
    first_seller_state = items.group_by("order_id", maintain_order=True).agg(pl.col("_sstate").first())["_sstate"].to_numpy()
    cross = first_seller_state != order_state
    approve_h = rng.exponential(10, n_orders).clip(0.1, 96)
    carrier_d = rng.exponential(2, n_orders).clip(0.2, 10)
    transit = np.where(cross, rng.normal(11, 4, n_orders), rng.normal(6, 2.5, n_orders)).clip(1, 60)
    est_days = np.where(cross, 20, 13) + rng.normal(0, 2, n_orders)
    est_days = est_days.clip(5, 40)
    delivered_days = approve_h / 24 + carrier_d + transit
    late = delivered_days > est_days

    status = rng.choice(["delivered", "shipped", "canceled", "unavailable", "invoiced", "processing", "approved"],
                        n_orders, p=[.965, .011, .007, .006, .004, .004, .003])
    td = lambda d: (np.asarray(d) * 86400).astype("int64").astype("timedelta64[s]")
    approved = purchase + td(approve_h / 24)
    carrier = approved + td(carrier_d)
    delivered = purchase + td(delivered_days)
    estimated = (purchase + td(est_days)).astype("datetime64[D]")
    d_ok = status == "delivered"
    shipped_ok = np.isin(status, ["delivered", "shipped"])

    # repeat purchase: customers whose first order was late are less likely to return
    # (implemented by re-pointing some later orders onto earlier customers)
    ci = cust_idx.copy()
    order_seq = np.argsort(purchase)              # chronological order
    first_late = {}
    for j in order_seq:
        first_late.setdefault(ci[j], bool(late[j]))
    n_repeat = int(0.03 * n_orders)
    pool_ok = [c for c, lt in first_late.items() if not lt]
    pool_late = [c for c, lt in first_late.items() if lt]
    late_share_in_repeats = 0.4 * len(pool_late) / max(1, len(first_late))  # late customers return less
    rep_pos = rng.choice(order_seq[n_orders // 5:], n_repeat, replace=False)
    for pos in rep_pos:
        pool = pool_late if rng.random() < late_share_in_repeats else pool_ok
        ci[pos] = pool[rng.integers(0, len(pool))]
    ci_final = ci

    unique_zip = rng.integers(1000, 99999, n_unique)
    customers = pl.DataFrame({
        "customer_id": customer_id,
        "customer_unique_id": unique_ids[ci_final],
        "customer_zip_code_prefix": unique_zip[ci_final],
        "customer_city": ["city_" + s.lower() for s in unique_state[ci_final]],
        "customer_state": unique_state[ci_final],
    })

    fmt = "%Y-%m-%d %H:%M:%S"
    def mask(a, ok):
        return pl.Series(np.where(ok, a.astype("datetime64[s]").astype(str), "")).replace("", None).str.replace("T", " ")

    orders = pl.DataFrame({
        "order_id": order_id, "customer_id": customer_id, "order_status": status,
        "order_purchase_timestamp": pl.Series(purchase.astype("datetime64[s]").astype(str)).str.replace("T", " "),
        "order_approved_at": mask(approved, ~np.isin(status, ["canceled", "unavailable"])),
        "order_delivered_carrier_date": mask(carrier, shipped_ok),
        "order_delivered_customer_date": mask(delivered, d_ok),
        "order_estimated_delivery_date": pl.Series(estimated.astype(str)).str.replace("T", " ") + " 00:00:00",
    })
    # dirty: ~0.2% delivered orders lose their delivered date (as in real Olist)
    drop = rng.random(n_orders) < .002
    orders = orders.with_columns(pl.when(pl.Series(drop & d_ok)).then(None).otherwise(pl.col("order_delivered_customer_date")).alias("order_delivered_customer_date"))

    ship_limit = (carrier + td(rng.uniform(1, 5, n_orders)))
    ship_by_order = dict(zip(order_id, ship_limit.astype("datetime64[s]").astype(str)))
    items = items.with_columns(
        pl.col("order_id").replace_strict(ship_by_order).str.replace("T", " ").alias("shipping_limit_date")
    ).drop("_sstate").select(["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"])

    # payments: sum matches items+freight, with a small share of mismatches
    tot = items.group_by("order_id").agg((pl.col("price") + pl.col("freight_value")).sum().alias("t"))
    tot_map = dict(zip(tot["order_id"].to_list(), tot["t"].to_list()))
    pay_rows = []
    for o in order_id:
        t = tot_map[o]
        if rng.random() < .01:
            t = t * rng.uniform(.9, 1.1)
        if rng.random() < .12:
            a = round(t * rng.uniform(.3, .7), 2)
            pay_rows += [(o, 1, "voucher", 1, a), (o, 2, "credit_card", int(rng.choice([1, 2, 3, 6])), round(t - a, 2))]
        else:
            ty = rng.choice(PAY, p=[.74, .19, .02, .05])
            pay_rows.append((o, 1, ty, int(rng.choice([1, 2, 3, 4, 6, 10], p=[.5, .1, .12, .08, .1, .1])) if ty == "credit_card" else 1, round(t, 2)))
    payments = pl.DataFrame(pay_rows, schema=["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"], orient="row")

    # reviews: ~98% of delivered orders; late lowers score
    rev = []
    for i in range(n_orders):
        if not d_ok[i] or rng.random() > .985:
            continue
        base = np.array([.05, .03, .08, .22, .62])
        if late[i]:
            base = np.array([.34, .14, .18, .16, .18])
        score = int(rng.choice([1, 2, 3, 4, 5], p=base / base.sum()))
        created = delivered[i] + td(rng.uniform(0, 5))
        rev.append((_hex(rng, 1)[0], order_id[i], score,
                    None, None, str(created.astype("datetime64[s]")).replace("T", " "),
                    str((created + td(rng.uniform(.1, 3))).astype("datetime64[s]")).replace("T", " ")))
    reviews = pl.DataFrame(rev, schema=["review_id", "order_id", "review_score", "review_comment_title", "review_comment_message", "review_creation_date", "review_answer_timestamp"], orient="row")
    # dirty: duplicate review_ids (real Olist has these)
    dups = reviews.sample(n=int(len(reviews) * .008), seed=seed)
    reviews = pl.concat([reviews, dups.with_columns(pl.col("order_id"))])

    products = pl.DataFrame({
        "product_id": product_id, "product_category_name": prod_cat,
        "product_name_lenght": rng.integers(20, 60, n_products),
        "product_description_lenght": rng.integers(100, 2000, n_products),
        "product_photos_qty": rng.integers(1, 8, n_products),
        "product_weight_g": rng.integers(100, 8000, n_products),
        "product_length_cm": rng.integers(10, 80, n_products),
        "product_height_cm": rng.integers(2, 50, n_products),
        "product_width_cm": rng.integers(8, 60, n_products)})
    products = products.with_columns(pl.when(pl.Series(rng.random(n_products) < .018)).then(None).otherwise(pl.col("product_category_name")).alias("product_category_name"))
    sellers = pl.DataFrame({"seller_id": seller_id, "seller_zip_code_prefix": rng.integers(1000, 99999, n_sellers),
                            "seller_city": ["city_" + s.lower() for s in seller_state], "seller_state": seller_state})
    trans = pl.DataFrame({"product_category_name": list(CATS), "product_category_name_english": list(CATS.values())})

    tables = {"customers": customers, "orders": orders, "order_items": items, "payments": payments,
              "reviews": reviews, "products": products, "sellers": sellers, "category_translation": trans}
    for k, df in tables.items():
        df.write_csv(out / FILES[k])
    (out / "_DEMO_DATA_MARKER.txt").write_text("Synthetic demo data generated by pipeline/make_demo_data.py - NOT real Olist data.\n")
    return {k: len(v) for k, v in tables.items()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--orders", type=int, default=30000)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    print(generate(Path(a.out), a.orders, a.seed))
