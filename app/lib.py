"""Shared helpers for the portal: cached data loading, formatting, theme."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "data"
ACCENT, ACCENT2, WARN, MUTED = "#2F6FED", "#12A594", "#E5484D", "#8B95A5"


@st.cache_data
def csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv")


@st.cache_data
def js(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text())


def meta() -> dict:
    return js("meta")


def links() -> dict:
    p = Path(__file__).parent / "links.json"
    return json.loads(p.read_text()) if p.exists() else {}


def is_demo() -> bool:
    return meta().get("data_source") == "demo"


def banner():
    if is_demo():
        st.warning("**DEMO DATA.** Numbers on this page come from a synthetic dataset with the same schema as the Olist Kaggle files. "
                   "They illustrate the method and are not real Olist results.", icon="⚠️")


def pfmt(p: float) -> str:
    return "p < 0.0001" if p < 1e-4 else f"p = {p:.4f}"


def brl(x: float) -> str:
    return f"R$ {x:,.0f}"


def month1_retention(cohorts: pd.DataFrame) -> float:
    """Share of all customers who bought again one month after their first purchase.
    Every customer counts once, so a tiny cohort cannot distort the result."""
    returned = cohorts.loc[cohorts.month_index == 1, "active_customers"].sum()
    return returned / cohorts.drop_duplicates("cohort_month").cohort_size.sum()


def style(fig, h=380):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=40, b=10), template="plotly_white",
                      font=dict(family="Inter, system-ui, sans-serif", size=13),
                      legend=dict(orientation="h", y=-0.2))
    return fig


def link_or_todo(label: str, key: str):
    url = links().get(key, "")
    if url:
        st.link_button(label, url)
    else:
        st.caption(f"{label}: _add your URL to `app/links.json` (key `{key}`)_")
