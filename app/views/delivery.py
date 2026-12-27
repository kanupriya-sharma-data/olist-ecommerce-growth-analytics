import plotly.express as px, streamlit as st
from lib import csv, js, banner, style, pfmt

banner(); st.title("Delivery performance and hypothesis test")
h = js("h1_results")
st.markdown("**H1:** orders delivered after the promised date get lower review scores and lower repeat-purchase rates.  \n"
            "**H0:** no difference. Alpha = 0.05, two-sided.")
r = csv("review_by_lateness")
r["share"] = r.orders / r.groupby("delivery").orders.transform("sum")
st.plotly_chart(style(px.bar(r, x="review_score", y="share", color="delivery", barmode="group", title="Review score distribution", color_discrete_map={"Late": "#E5484D", "On time": "#2F6FED"}), 340), width="stretch")
c = st.columns(3)
c[0].metric("Mean score gap", f"{h['diff_in_means']:.2f}", f"95% CI {h['ci95_low']:.2f} to {h['ci95_high']:.2f}", delta_color="off")
c[1].metric("Cohen's d", f"{h['cohens_d']:.2f}")
c[2].metric("Logit odds ratio (1-2 star | late)", f"{h['logit_late_odds_ratio']:.1f}", f"CI {h['logit_late_or_ci_low']:.1f} to {h['logit_late_or_ci_high']:.1f}", delta_color="off")
st.table({"Test": ["Welch t-test (score)", "Mann-Whitney U (score, ordinal-safe)", "Two-proportion z (1-2 star rate)", "Two-proportion z (repeat purchase)"],
          "Result": [f"t = {h['welch_t']:.1f}, {pfmt(h['welch_p'])}", pfmt(h["mannwhitney_p"]),
                     f"{h['low_score_rate_late']:.1%} vs {h['low_score_rate_on_time']:.1%}, {pfmt(h['low_score_p'])}",
                     f"{h['repeat_rate_after_late_first']:.2%} vs {h['repeat_rate_after_on_time_first']:.2%}, {pfmt(h['repeat_p'])}"]})
st.caption(h["caveat"])
st.subheader("Where is delivery worst?")
d = csv("delivery_by_state")
st.plotly_chart(style(px.scatter(d, x="avg_delivery_days", y="late_rate", size="delivered_orders", text="state", title="State lanes: speed vs lateness (bubble = orders)"), 420), width="stretch")
