"""Step 6 - SIMULATED A/B test on top of real/demo order values. Clearly labelled as a simulation.
Scenario: a free-shipping threshold nudges basket size. We (a) size the test, (b) simulate it,
(c) run an SRM check, (d) show how 'peeking' inflates false positives."""
from __future__ import annotations
import numpy as np
from scipy import stats as st


def order_values(con) -> np.ndarray:
    # sorted, because a seeded random sample only repeats if the rows are in the same order
    return np.asarray(con.execute("""SELECT round(items_value,2) AS items_value FROM fact_orders
        WHERE items_value>0 AND order_status NOT IN ('canceled','unavailable') ORDER BY order_id""").fetchnumpy()["items_value"], float)


def sample_size_per_arm(sd: float, mde: float, alpha=0.05, power=0.8) -> int:
    za, zb = st.norm.ppf(1 - alpha / 2), st.norm.ppf(power)
    return int(np.ceil(2 * ((za + zb) * sd / mde) ** 2))


def simulate_ab(order_values: np.ndarray, true_lift_pct=0.05, n_per_arm=None, seed=7, split=0.5) -> dict:
    rng = np.random.default_rng(seed)
    sd = float(order_values.std(ddof=1)); mean = float(order_values.mean())
    mde = mean * 0.05
    need = sample_size_per_arm(sd, mde)
    n = n_per_arm or need
    control = rng.choice(order_values, n)
    treat = rng.choice(order_values, n) * (1 + true_lift_pct)
    t = st.ttest_ind(treat, control, equal_var=False)
    diff = treat.mean() - control.mean()
    se = np.sqrt(treat.var(ddof=1) / n + control.var(ddof=1) / n)
    # SRM: observed assignment counts vs expected 50/50 (here we simulate a clean randomiser and a broken one)
    ok_counts = rng.binomial(2 * n, split)
    broken_counts = int(2 * n * 0.47)
    srm_ok = st.chisquare([ok_counts, 2 * n - ok_counts], [n, n])
    srm_bad = st.chisquare([broken_counts, 2 * n - broken_counts], [n, n])
    return {
        "scenario": "SIMULATION - free-shipping threshold raises order value by an assumed lift",
        "baseline_mean_order_value": mean, "baseline_sd": sd, "assumed_true_lift_pct": true_lift_pct,
        "mde_abs": mde, "required_n_per_arm": need, "n_per_arm_used": n,
        "control_mean": float(control.mean()), "treatment_mean": float(treat.mean()),
        "observed_lift_pct": float(diff / control.mean()), "ci95_low": float(diff - 1.96 * se), "ci95_high": float(diff + 1.96 * se),
        "t": float(t.statistic), "p_value": float(t.pvalue), "significant": bool(t.pvalue < 0.05),
        "srm_clean_p": float(srm_ok.pvalue), "srm_broken_p": float(srm_bad.pvalue),
        "srm_note": "p < 0.001 on the assignment counts means the experiment is invalid regardless of the outcome metric",
    }


def peeking_simulation(order_values: np.ndarray, n_sims=400, n_per_arm=2000, looks=10, seed=11) -> dict:
    """A/A test (no real effect). Stop at the first look with p<0.05 -> false-positive rate balloons."""
    rng = np.random.default_rng(seed)
    checkpoints = np.linspace(n_per_arm // looks, n_per_arm, looks).astype(int)
    fp_peek = fp_final = 0
    for _ in range(n_sims):
        a = rng.choice(order_values, n_per_arm); b = rng.choice(order_values, n_per_arm)
        if any(st.ttest_ind(a[:k], b[:k], equal_var=False).pvalue < 0.05 for k in checkpoints):
            fp_peek += 1
        if st.ttest_ind(a, b, equal_var=False).pvalue < 0.05:
            fp_final += 1
    return {"n_sims": n_sims, "looks": looks, "false_positive_rate_single_look": fp_final / n_sims,
            "false_positive_rate_peeking": fp_peek / n_sims, "nominal_alpha": 0.05}
