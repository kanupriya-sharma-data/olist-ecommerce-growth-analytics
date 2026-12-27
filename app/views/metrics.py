import plotly.express as px, streamlit as st
from lib import csv, banner, style, ACCENT, ACCENT2, brl

banner(); st.title("Business metrics")
k = csv("monthly_kpis"); k["month"] = k["month"].astype(str)
a, b = st.columns(2)
a.plotly_chart(style(px.bar(k, x="month", y="revenue", title="Monthly revenue (BRL)", color_discrete_sequence=[ACCENT])), width="stretch")
b.plotly_chart(style(px.line(k, x="month", y="aov", title="Average order value (BRL)", markers=True, color_discrete_sequence=[ACCENT2])), width="stretch")
a, b = st.columns(2)
a.plotly_chart(style(px.line(k, x="month", y="avg_review", title="Average review score", markers=True, range_y=[1, 5])), width="stretch")
b.plotly_chart(style(px.line(k, x="month", y="late_rate", title="Late delivery rate", markers=True, color_discrete_sequence=["#E5484D"])), width="stretch")
st.subheader("Funnel (order lifecycle)")
f = csv("funnel"); st.plotly_chart(style(px.funnel(f, x="orders", y="stage", color_discrete_sequence=[ACCENT]), 320), width="stretch")
st.subheader("Categories and payments")
c = csv("category_performance").head(10)
a, b = st.columns(2)
a.plotly_chart(style(px.bar(c.sort_values("revenue"), x="revenue", y="category", orientation="h", title="Top categories by revenue", color_discrete_sequence=[ACCENT])), width="stretch")
p = csv("payment_mix"); b.plotly_chart(style(px.pie(p, names="payment_type", values="orders", title="Payment type share (orders)", hole=.5)), width="stretch")
with st.expander("SQL behind this page"):
    st.code("sql/duckdb/20_analytics.sql  ->  monthly_kpis, funnel, category_performance, payment_mix", language="text")
