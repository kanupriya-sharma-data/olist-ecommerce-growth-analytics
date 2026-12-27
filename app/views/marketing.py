import plotly.express as px, streamlit as st
from lib import csv, js, banner, style

banner(); st.title("Marketing unit economics")
st.error("**SYNTHETIC LAYER.** Olist has no ad-spend or channel data. Channel assignment and CAC below are simulated (seeded) to demonstrate CAC / ROAS / LTV:CAC mechanics. "
         "Real part: customers, order revenue, repeat behaviour.", icon="🧪")
a = js("mkt_assumptions"); ch = csv("mkt_by_channel"); mo = csv("mkt_by_month")
with st.expander("Assumptions (editable in pipeline/marketing.py)"):
    st.json(a)
c1, c2 = st.columns(2)
paid = ch[ch.spend > 0]
c1.plotly_chart(style(px.bar(paid, x="channel", y="roas", title="ROAS by channel (first-order revenue / spend)")), width="stretch")
c2.plotly_chart(style(px.bar(paid, x="channel", y="ltv_to_cac", title="LTV:CAC by channel (gross margin basis)", color_discrete_sequence=["#12A594"])), width="stretch")
mo["month"] = mo["month"].astype(str)
st.plotly_chart(style(px.line(mo, x="month", y="blended_cac", title="Blended CAC over time (BRL, simulated)", markers=True)), width="stretch")
st.dataframe(ch.round(2), width="stretch", hide_index=True)
st.markdown("**Interview talking point:** with ~97% one-time buyers, LTV is almost entirely the first order, so LTV:CAC below 3 on paid channels says to fix repeat purchase or cut CAC before scaling spend.")
