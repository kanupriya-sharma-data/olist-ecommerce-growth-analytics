"""Step 3 - LOAD into DuckDB (idempotent). Staging tables are replaced; the star schema is rebuilt
from SQL files. Running the pipeline twice gives identical row counts."""
from __future__ import annotations
import duckdb
import polars as pl
from pipeline.config import SQL_DIR


def load(clean: dict[str, pl.DataFrame], db_path) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(db_path))
    con.execute("CREATE SCHEMA IF NOT EXISTS stg")
    for name, df in clean.items():
        con.register("_df", df.to_arrow())
        con.execute(f"CREATE OR REPLACE TABLE stg.{name} AS SELECT * FROM _df")
        con.unregister("_df")
    con.execute((SQL_DIR / "10_star_schema.sql").read_text())
    return con


def row_counts(con) -> dict[str, int]:
    out = {}
    for (s, t) in con.execute("select table_schema, table_name from information_schema.tables where table_schema in ('stg','main') order by 1,2").fetchall():
        out[f"{s}.{t}"] = con.execute(f'select count(*) from "{s}"."{t}"').fetchall()[0][0]
    return out


def qpl(con, sql: str) -> pl.DataFrame:
    """Run SQL and return a polars DataFrame."""
    return pl.from_arrow(con.cursor().sql(sql).to_arrow_table())
