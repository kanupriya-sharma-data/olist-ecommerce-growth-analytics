import plotly.express as px, streamlit as st
from lib import csv, banner, style

banner(); st.title("RFM segmentation")
st.caption("Recency (days since last order), Frequency (orders), Monetary (item revenue). Scored 1-5 with NTILE in SQL, then mapped to named segments.")
s = csv("rfm_summary")
a, b = st.columns(2)
a.plotly_chart(style(px.bar(s, x="segment", y="customers", title="Customers per segment")), width="stretch")
b.plotly_chart(style(px.pie(s, names="segment", values="total_revenue", title="Revenue share by segment", hole=.5)), width="stretch")
st.dataframe(s, width="stretch", hide_index=True)
top = s.iloc[0]
st.markdown(f"**Action sketch:** the largest revenue segment is **{top.segment}** ({top.customers:,} customers). "
            "Because ~97% of Olist customers buy once, the playbook is a second-purchase journey for _New_ and _New high-value_ customers, not loyalty tiers.")
