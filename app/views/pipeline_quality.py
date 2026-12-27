import streamlit as st
from lib import csv, js, banner, meta

banner(); st.title("Pipeline and data quality")
m = meta()
st.markdown(f"Last run **{m['run_utc']}** · source **{m['data_source']}** · runtime {m['runtime_s']}s · {m['validation_passed']}/{m['validation_total']} checks passed")
st.graphviz_chart("""digraph G { rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#EAF1FF", fontname="Helvetica"];
 raw [label="Raw CSVs\\n(8 Olist files)"]; clean [label="clean.py\\npolars"]; val [label="validate.py\\n26 checks"]; wh [label="DuckDB\\nstg -> star schema"]; sql [label="20_analytics.sql\\n10 queries"]; stats [label="stats.py\\nexperiment.py\\nmarketing.py"]; app [label="Streamlit\\nportal"];
 raw -> clean -> val -> wh -> sql -> app; wh -> stats -> app; }""")
st.subheader("Validation results")
v = csv("validation_results"); v["status"] = v.passed.map({True: "PASS", False: "FAIL"})
st.dataframe(v[["check", "status", "severity", "detail"]], width="stretch", hide_index=True)
st.subheader("Cleaning log (nothing dropped silently)")
st.dataframe(csv("cleaning_log"), width="stretch", hide_index=True)
st.subheader("Warehouse row counts")
st.dataframe(csv("row_counts"), width="stretch", hide_index=True)
st.caption("Reconciliation rule: raw vs cleaned row counts must agree within 3%, otherwise the run aborts before loading. Re-running is idempotent (staging replaced, star rebuilt).")
