import plotly.express as px, streamlit as st
from lib import csv, banner, style

banner(); st.title("Cohort retention")
st.caption("Cohort = month of a customer's first valid order. Cell = share of that cohort buying again N months later. Identity uses customer_unique_id (not customer_id).")
c = csv("cohort_retention"); c["cohort_month"] = c["cohort_month"].astype(str)
maxm = int(st.slider("Months since first purchase to show", 1, int(c.month_index.max()), min(12, int(c.month_index.max()))))
piv = c[c.month_index <= maxm].pivot(index="cohort_month", columns="month_index", values="retention")
fig = px.imshow(piv.iloc[:, 1:], aspect="auto", color_continuous_scale="Blues", labels=dict(color="Retention", x="Months later", y="Cohort"), text_auto=".1%")
st.plotly_chart(style(fig, 560), width="stretch")
m1 = c[c.month_index == 1].retention.mean()
st.markdown(f"**Reading it:** average month-1 retention is **{m1:.2%}**. Rows from the most recent months are incomplete by construction (right-censored), so do not read their blank cells as zero.")
with st.expander("How the SQL works"):
    st.code("""WITH first AS (SELECT customer_unique_id, min(purchase_month) AS cohort_month FROM v GROUP BY 1),
act AS (SELECT DISTINCT cohort_month, customer_unique_id,
        date_diff('month', cohort_month, purchase_month) AS month_index FROM v JOIN first USING (customer_unique_id))
SELECT cohort_month, month_index, count(*) AS active, count(*)*1.0/cohort_size AS retention ...""", language="sql")
