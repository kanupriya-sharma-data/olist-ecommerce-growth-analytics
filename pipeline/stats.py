"""Step 5 - hypothesis tests. H1: late delivery reduces review score and repeat purchase.
All numbers are computed from the warehouse; nothing is hard-coded."""
from __future__ import annotations
import json
from math import sqrt
import numpy as np
import polars as pl
from scipy import stats as st
import statsmodels.api as sm


def _ci_diff_means(a, b, z=1.96):
    d = a.mean() - b.mean()
    se = sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return d, d - z * se, d + z * se


def two_prop_ztest(x1, n1, x2, n2):
    p1, p2 = x1 / n1, x2 / n2
    p = (x1 + x2) / (n1 + n2)
    se = sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se if se else 0.0
    pval = 2 * (1 - st.norm.cdf(abs(z)))
    se_u = sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return {"p1": p1, "p2": p2, "diff": p1 - p2, "ci_low": p1 - p2 - 1.96 * se_u, "ci_high": p1 - p2 + 1.96 * se_u, "z": z, "p_value": pval}


def run_h1(con) -> dict:
    df = con.execute("""SELECT is_late, review_score FROM fact_orders
                        WHERE delivered_ts IS NOT NULL AND review_score IS NOT NULL ORDER BY order_id""").fetchdf()
    late = df[df.is_late == 1].review_score.to_numpy(float)
    ontime = df[df.is_late == 0].review_score.to_numpy(float)
    t = st.ttest_ind(late, ontime, equal_var=False)               # Welch
    mw = st.mannwhitneyu(late, ontime, alternative="two-sided")  # robust to ordinal scores
    d, lo, hi = _ci_diff_means(late, ontime)
    pooled = sqrt(((len(late) - 1) * late.var(ddof=1) + (len(ontime) - 1) * ontime.var(ddof=1)) / (len(late) + len(ontime) - 2))
    low_late, low_on = int((late <= 2).sum()), int((ontime <= 2).sum())
    prop = two_prop_ztest(low_late, len(late), low_on, len(ontime))

    rep = con.execute("""
      WITH f AS (SELECT customer_unique_id, is_late FROM fact_orders WHERE customer_order_seq=1 AND delivered_ts IS NOT NULL),
           r AS (SELECT DISTINCT customer_unique_id, 1 AS rep FROM fact_orders WHERE customer_order_seq=2)
      SELECT f.is_late, count(*) n, sum(coalesce(r.rep,0)) x FROM f LEFT JOIN r USING (customer_unique_id) GROUP BY 1""").fetchall()
    m = {int(a): (int(b), int(c)) for a, b, c in rep}
    rp = two_prop_ztest(m[1][1], m[1][0], m[0][1], m[0][0])

    # regression: review<=2 ~ late + delivery_days_vs_estimate + freight  (logit)
    d2 = con.execute("""SELECT (review_score<=2)::INT AS low, is_late, freight_value, items_value
                        FROM fact_orders WHERE delivered_ts IS NOT NULL AND review_score IS NOT NULL ORDER BY order_id""").fetchdf()
    X = sm.add_constant(d2[["is_late", "freight_value", "items_value"]].astype(float))
    lg = sm.Logit(d2["low"].astype(float), X).fit(disp=0)
    return {
        "hypothesis": "H1: late delivery lowers review scores and repeat purchase",
        "n_late": int(len(late)), "n_on_time": int(len(ontime)),
        "mean_review_late": float(late.mean()), "mean_review_on_time": float(ontime.mean()),
        "diff_in_means": float(d), "ci95_low": float(lo), "ci95_high": float(hi),
        "welch_t": float(t.statistic), "welch_p": float(t.pvalue),
        "mannwhitney_p": float(mw.pvalue), "cohens_d": float(d / pooled),
        "low_score_rate_late": prop["p1"], "low_score_rate_on_time": prop["p2"],
        "low_score_diff": prop["diff"], "low_score_ci_low": prop["ci_low"], "low_score_ci_high": prop["ci_high"], "low_score_p": prop["p_value"],
        "repeat_rate_after_late_first": rp["p1"], "repeat_rate_after_on_time_first": rp["p2"],
        "repeat_diff": rp["diff"], "repeat_ci_low": rp["ci_low"], "repeat_ci_high": rp["ci_high"], "repeat_p": rp["p_value"],
        "repeat_n_late": m[1][0], "repeat_n_on_time": m[0][0],
        "logit_late_odds_ratio": float(np.exp(lg.params["is_late"])),
        "logit_late_or_ci_low": float(np.exp(lg.conf_int().loc["is_late", 0])),
        "logit_late_or_ci_high": float(np.exp(lg.conf_int().loc["is_late", 1])),
        "logit_late_p": float(lg.pvalues["is_late"]),
        "caveat": "Observational data: association, not proof of causation (confounders: distance, category, seller).",
    }


def write_json(obj, path):
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, default=float)
