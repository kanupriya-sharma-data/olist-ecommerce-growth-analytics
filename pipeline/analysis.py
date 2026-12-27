"""Step 4 - run every named query in sql/duckdb/20_analytics.sql and export CSV marts for the portal."""
from __future__ import annotations
import re
from pathlib import Path
import polars as pl
from pipeline.load import qpl
from pipeline.config import SQL_DIR, EXPORT_DIR


def parse_named_queries(text: str) -> dict[str, str]:
    parts = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip().rstrip(";") for i in range(1, len(parts), 2)}


def run_analytics(con, out_dir: Path = EXPORT_DIR) -> dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    qs = parse_named_queries((SQL_DIR / "20_analytics.sql").read_text())
    counts = {}
    for name, q in qs.items():
        df = qpl(con, q)
        counts[name] = len(df)
        if name == "rfm_segments":   # customer-level: keep out of the public repo, publish the summary only
            df.group_by("segment").agg(
                pl.len().alias("customers"), pl.col("recency_days").mean().round(1).alias("avg_recency_days"),
                pl.col("frequency").mean().round(3).alias("avg_orders"), pl.col("monetary").mean().round(2).alias("avg_revenue"),
                pl.col("monetary").sum().round(2).alias("total_revenue")).sort("total_revenue", descending=True
            ).write_csv(out_dir / "rfm_summary.csv")
            continue
        df.write_csv(out_dir / f"{name}.csv")
    return counts
