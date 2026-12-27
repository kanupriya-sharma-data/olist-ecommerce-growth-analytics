"""Entry point:  streamlit run app/streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="Kanupriya Sharma | E-commerce Growth Analytics", page_icon="📊", layout="wide")

pages = {
    "Story": [st.Page("views/overview.py", title="Overview", icon="🏠", default=True),
              st.Page("views/metrics.py", title="Business metrics", icon="📈")],
    "Customers": [st.Page("views/cohorts.py", title="Cohort retention", icon="🔁"),
                  st.Page("views/rfm.py", title="RFM segments", icon="🎯")],
    "Operations & Stats": [st.Page("views/delivery.py", title="Delivery & hypothesis test", icon="🚚"),
                           st.Page("views/experiment.py", title="A/B test simulation", icon="🧪")],
    "Marketing": [st.Page("views/marketing.py", title="Unit economics (synthetic)", icon="💸")],
    "Engineering": [st.Page("views/pipeline_quality.py", title="Pipeline & data quality", icon="🛠️"),
                    st.Page("views/sql_console.py", title="SQL console", icon="⌨️"),
                    st.Page("views/skills.py", title="Skills map & links", icon="🧭")],
}
st.navigation(pages).run()
with st.sidebar:
    st.caption("Built by **Kanupriya Sharma**, Data Analyst")
    from lib import meta
    m = meta()
    st.caption(f"Data: **{m['data_source']}** · refreshed {m['run_utc'][:10]}")
