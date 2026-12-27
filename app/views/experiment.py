import numpy as np, plotly.graph_objects as go, streamlit as st
from scipy import stats as st_
from lib import js, banner, style, pfmt, meta

banner(); st.title("A/B test simulation: free-shipping threshold")
st.warning("This is a SIMULATION built on observed order values with an ASSUMED effect. It demonstrates experiment design; it is not a result from a real test.", icon="🧪")
e = js("experiment_results"); ab, pk = e["ab"], e["peeking"]
st.subheader("1. Plan before you run")
c = st.columns(3)
c[0].metric("Baseline order value", f"R$ {ab['baseline_mean_order_value']:.0f}")
c[1].metric("MDE (5% of mean)", f"R$ {ab['mde_abs']:.1f}")
c[2].metric("Required orders / arm", f"{ab['required_n_per_arm']:,}")
st.subheader("2. Outcome (simulated)")
st.markdown(f"Control R$ {ab['control_mean']:.1f} vs Treatment R$ {ab['treatment_mean']:.1f} → observed lift **{ab['observed_lift_pct']:.1%}** "
            f"(95% CI of difference R$ {ab['ci95_low']:.1f} to {ab['ci95_high']:.1f}, {pfmt(ab['p_value'])}). Assumed true lift: {ab['assumed_true_lift_pct']:.0%}.")
st.subheader("3. Sample-ratio mismatch check")
st.markdown(f"Clean randomiser: chi-square {pfmt(ab['srm_clean_p'])} → OK. A 47/53 split: {pfmt(ab['srm_broken_p'])} → **invalid experiment**; fix assignment before reading any metric.")
st.subheader("4. Why you must not peek")
st.markdown(f"In {pk['n_sims']} A/A tests (no real effect), checking {pk['looks']} times and stopping at the first p < 0.05 produced "
            f"**{pk['false_positive_rate_peeking']:.0%}** false positives vs **{pk['false_positive_rate_single_look']:.0%}** with one pre-planned look (nominal {pk['nominal_alpha']:.0%}).")
st.subheader("Try it: power calculator")
sd, mean = ab["baseline_sd"], ab["baseline_mean_order_value"]
lift = st.slider("Minimum lift to detect (%)", 1, 15, 5) / 100
power = st.select_slider("Power", [0.7, 0.8, 0.9], 0.8)
alpha = st.select_slider("Alpha", [0.01, 0.05, 0.1], 0.05)
n = int(np.ceil(2 * ((st_.norm.ppf(1 - alpha / 2) + st_.norm.ppf(power)) * sd / (mean * lift)) ** 2))
st.metric("Orders needed per arm", f"{n:,}")
xs = np.linspace(1, 15, 30)
ns = [2 * ((st_.norm.ppf(1 - alpha / 2) + st_.norm.ppf(power)) * sd / (mean * x / 100)) ** 2 for x in xs]
fig = go.Figure(go.Scatter(x=xs, y=ns, mode="lines")); fig.update_layout(xaxis_title="Lift to detect (%)", yaxis_title="Orders per arm", yaxis_type="log")
st.plotly_chart(style(fig, 320), width="stretch")
