"""Orchestrator: raw CSV -> clean -> validate -> load (DuckDB) -> analytics -> stats -> experiment -> marketing -> export.
Usage:  python -m pipeline.run_pipeline            (uses data/raw, or OLIST_RAW_DIR)
        python -m pipeline.run_pipeline --demo     (generates synthetic Olist-shaped data first)"""
from __future__ import annotations
import argparse, json, logging, sys, time
from datetime import datetime, timezone
import numpy as np
from pipeline import clean as C, validate as V, load as L, analysis as A, stats as S, experiment as E, marketing as M
from pipeline.config import RAW_DIR, WAREHOUSE, EXPORT_DIR, LOG_DIR


def setup_logging():
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(LOG_DIR / "pipeline.log")])
    return logging.getLogger("pipeline")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="generate synthetic Olist-shaped data into the raw dir first")
    ap.add_argument("--orders", type=int, default=30000)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args(argv)
    log = setup_logging(); t0 = time.time()

    if a.demo:
        from pipeline.make_demo_data import generate
        log.info("generating synthetic demo data: %s", generate(RAW_DIR, a.orders))
    is_demo = (RAW_DIR / "_DEMO_DATA_MARKER.txt").exists()
    log.info("source=%s dir=%s", "DEMO (synthetic)" if is_demo else "REAL Olist", RAW_DIR)

    raw = C.read_raw(RAW_DIR)
    cleaned, clog = C.clean(raw)
    for r in clog:
        log.info("clean %-12s %-70s %6d -> %6d", r["table"], r["rule"], r["rows_before"], r["rows_after"])
    results = V.validate(raw, cleaned)
    for r in results:
        log.log(logging.INFO if r["passed"] else (logging.ERROR if r["severity"] == "error" else logging.WARNING),
                "validate %-34s %s %s", r["check"], "PASS" if r["passed"] else "FAIL", r["detail"])
    errs = V.failed_errors(results)
    if errs:
        log.error("%d validation errors - aborting before load", len(errs)); return 1

    WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
    con = L.load(cleaned, WAREHOUSE)
    counts = L.row_counts(con); log.info("loaded %s", counts)
    if a.no_export:
        return 0
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    log.info("analytics exported: %s", A.run_analytics(con))

    h1 = S.run_h1(con); S.write_json(h1, EXPORT_DIR / "h1_results.json")
    ov = con.execute("SELECT items_value FROM fact_orders WHERE items_value>0 AND order_status NOT IN ('canceled','unavailable')").fetchnumpy()["items_value"]
    ab = E.simulate_ab(np.asarray(ov, float)); peek = E.peeking_simulation(np.asarray(ov, float))
    S.write_json({"ab": ab, "peeking": peek}, EXPORT_DIR / "experiment_results.json")
    by_ch, by_mo = M.build_marketing(con)
    by_ch.write_csv(EXPORT_DIR / "mkt_by_channel.csv"); by_mo.write_csv(EXPORT_DIR / "mkt_by_month.csv")
    S.write_json(M.ASSUMPTIONS, EXPORT_DIR / "mkt_assumptions.json")

    import polars as pl
    pl.DataFrame(results).write_csv(EXPORT_DIR / "validation_results.csv")
    pl.DataFrame(clog).write_csv(EXPORT_DIR / "cleaning_log.csv")
    pl.DataFrame({"table": list(counts), "rows": list(counts.values())}).write_csv(EXPORT_DIR / "row_counts.csv")
    k = con.execute("""SELECT count(*) orders, count(DISTINCT customer_unique_id) customers, round(sum(items_value),0) revenue,
                       min(purchase_date)::VARCHAR first_date, max(purchase_date)::VARCHAR last_date FROM fact_orders
                       WHERE order_status NOT IN ('canceled','unavailable')""").fetchall()[0]
    meta = {"data_source": "demo" if is_demo else "real", "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "orders": k[0], "customers": k[1], "revenue": k[2], "first_date": k[3], "last_date": k[4],
            "validation_passed": sum(r["passed"] for r in results), "validation_total": len(results),
            "runtime_s": round(time.time() - t0, 1)}
    S.write_json(meta, EXPORT_DIR / "meta.json")
    log.info("done in %.1fs  meta=%s", time.time() - t0, meta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
