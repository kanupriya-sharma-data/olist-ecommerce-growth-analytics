import re
import duckdb, streamlit as st
from lib import DATA, banner, csv

banner(); st.title("SQL console")
st.caption("Read-only. Runs on the published aggregate tables (not raw data). SELECT / WITH only, one statement, 1,000-row cap, external file access disabled.")
TABLES = ["monthly_kpis", "cohort_retention", "rfm_summary", "funnel", "delivery_by_state", "review_by_lateness",
          "category_performance", "payment_mix", "repeat_by_first_order_lateness", "seller_scorecard", "mkt_by_channel", "mkt_by_month"]
BLOCK = re.compile(r"\b(attach|detach|copy|export|install|load|pragma|set|call|create|drop|alter|insert|update|delete|replace|truncate|read_\w+|glob|from_\w+|parquet_\w+|duckdb_\w+|pg_\w+|checkpoint|vacuum|use)\b", re.I)


def safe(q: str):
    q = re.sub(r"--[^\n]*", "", q); q = re.sub(r"/\*.*?\*/", "", q, flags=re.S).strip().rstrip(";").strip()
    if not q: return None, "Empty query."
    if ";" in q: return None, "Only one statement is allowed."
    if not re.match(r"^(select|with)\b", q, re.I): return None, "Only SELECT / WITH queries are allowed."
    bad = BLOCK.search(q)
    if bad: return None, f"Keyword not allowed: {bad.group(0)}"
    return q, None


@st.cache_resource
def con():
    c = duckdb.connect(config={"enable_external_access": False})
    for t in TABLES:
        c.register(t, csv(t))
    return c


EX = {"Revenue by month": "SELECT month, revenue, orders FROM monthly_kpis ORDER BY month",
      "Month-1 retention by cohort": "SELECT cohort_month, retention FROM cohort_retention WHERE month_index = 1 ORDER BY 1",
      "Worst delivery states": "SELECT state, late_rate, avg_review FROM delivery_by_state ORDER BY late_rate DESC LIMIT 5",
      "Window fn: running revenue": "SELECT month, revenue, sum(revenue) OVER (ORDER BY month) AS cumulative FROM monthly_kpis ORDER BY month"}
pick = st.selectbox("Examples", list(EX))
q = st.text_area("Query", EX[pick], height=130)
with st.expander("Tables and columns"):
    for t in TABLES:
        st.markdown(f"**{t}**: " + ", ".join(csv(t).columns))
if st.button("Run", type="primary"):
    sq, err = safe(q)
    if err: st.error(err)
    else:
        try:
            st.dataframe(con().cursor().execute(f"SELECT * FROM ({sq}) LIMIT 1000").fetchdf(), width="stretch")
        except Exception as e:
            st.error(f"Query error: {e}")
