import polars as pl, pytest
from pipeline import clean as C, validate as V, load as L, stats as S, experiment as E
from pipeline.make_demo_data import generate


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    d = tmp_path_factory.mktemp("raw"); generate(d, 3000, seed=1)
    raw = C.read_raw(d); cleaned, log = C.clean(raw)
    con = L.load(cleaned, tmp_path_factory.mktemp("db") / "w.duckdb")
    return raw, cleaned, log, con


def test_clean_dedupes_reviews(env):
    raw, cleaned, _, _ = env
    assert cleaned["reviews"]["order_id"].is_unique().all()
    assert len(cleaned["reviews"]) <= len(raw["reviews"])


def test_validation_passes_on_good_data(env):
    raw, cleaned, _, _ = env
    assert V.failed_errors(V.validate(raw, cleaned)) == []


def test_validation_catches_orphans(env):
    raw, cleaned, _, _ = env
    ghost = pl.when(pl.int_range(pl.len()) == 0).then(pl.lit("ghost")).otherwise(pl.col("order_id")).alias("order_id")
    bad = dict(cleaned); bad["order_items"] = cleaned["order_items"].with_columns(ghost)
    assert any(r["check"].startswith("fk_order_items.order_id") for r in V.failed_errors(V.validate(raw, bad)))


def test_validation_catches_reconciliation_drift(env):
    raw, cleaned, _, _ = env
    bad = dict(cleaned); bad["orders"] = cleaned["orders"].head(int(len(cleaned["orders"]) * .9))
    assert any(r["check"] == "reconcile_rows_orders" for r in V.failed_errors(V.validate(raw, bad)))


def test_load_is_idempotent(env, tmp_path):
    _, cleaned, _, _ = env
    c1 = L.row_counts(L.load(cleaned, tmp_path / "x.duckdb")); c2 = L.row_counts(L.load(cleaned, tmp_path / "x.duckdb"))
    assert c1 == c2


def test_customer_grain_is_person_not_customer_id(env):
    _, cleaned, _, con = env
    n_people = con.execute("select count(*) from dim_customer").fetchall()[0][0]
    assert n_people <= len(cleaned["customers"])
    assert con.execute("select count(*) - count(distinct order_id) from fact_orders").fetchall()[0][0] == 0


def test_h1_direction(env):
    *_, con = env
    h = S.run_h1(con)
    assert h["mean_review_late"] < h["mean_review_on_time"] and h["welch_p"] < 0.05


def test_sample_size_monotonic():
    assert E.sample_size_per_arm(100, 5) > E.sample_size_per_arm(100, 10)
