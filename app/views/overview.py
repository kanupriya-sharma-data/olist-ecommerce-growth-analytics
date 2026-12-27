import streamlit as st
from lib import csv, js, meta, banner, brl, pfmt, links, link_or_todo, is_demo

banner()
m, h1, ab = meta(), js("h1_results"), js("experiment_results")["ab"]
k = csv("monthly_kpis")
st.title("E-commerce Growth Analytics")
st.markdown("**Question:** where does a marketplace lose customers, and is delivery performance the lever worth fixing first?  \n"
            "Dataset: Olist Brazilian e-commerce orders (Kaggle, 2016-2018)." + (" _Currently showing a synthetic stand-in._" if is_demo() else ""))

c = st.columns(4)
c[0].metric("Orders analysed", f"{m['orders']:,}")
c[1].metric("Customers", f"{m['customers']:,}")
c[2].metric("Revenue (items)", brl(m["revenue"]))
c[3].metric("Validation checks passed", f"{m['validation_passed']}/{m['validation_total']}")

st.subheader("Findings")
rep = csv("repeat_by_first_order_lateness").set_index("first_order")["repeat_rate"]
coh = csv("cohort_retention"); m1 = coh[coh.month_index == 1].retention.mean()
st.markdown(f"""
1. **Late delivery hurts satisfaction.** Late orders average **{h1['mean_review_late']:.2f}** stars vs **{h1['mean_review_on_time']:.2f}** on time
   (difference {h1['diff_in_means']:.2f}, 95% CI {h1['ci95_low']:.2f} to {h1['ci95_high']:.2f}, Welch {pfmt(h1['welch_p'])}).
   1-2 star reviews: **{h1['low_score_rate_late']:.0%}** late vs **{h1['low_score_rate_on_time']:.0%}** on time.
2. **Repeat purchase is low and weaker after a late first order:** {rep.get('First order late', float('nan')):.2%} vs {rep.get('First order on time', float('nan')):.2%}
   (difference {h1['repeat_diff']:.2%}, 95% CI {h1['repeat_ci_low']:.2%} to {h1['repeat_ci_high']:.2%}, {pfmt(h1['repeat_p'])}).
3. **Month-1 cohort retention averages {m1:.2%}.** Growth here is acquisition-led; retention is the gap.
4. **Experiment design:** a simulated free-shipping test needs about **{ab['required_n_per_arm']:,} orders per arm** to detect a 5% lift in order value.
""")
st.info(h1["caveat"], icon="ℹ️")
st.subheader("Recommendation")
st.markdown("Prioritise delivery-promise accuracy and carrier performance on the slowest state lanes before spending more on acquisition; "
            "then test a free-shipping threshold with a pre-registered sample size and an SRM check. "
            "_(Wording is conditional on the data source; re-read after running on the real dataset.)_")
st.divider()
cols = st.columns(4)
with cols[0]: link_or_todo("GitHub repo", "github_repo")
with cols[1]: link_or_todo("Power BI report", "powerbi_report_screenshots")
with cols[2]: link_or_todo("Loom walkthrough", "loom_walkthrough")
with cols[3]: link_or_todo("1-page memo", "memo_pdf")
