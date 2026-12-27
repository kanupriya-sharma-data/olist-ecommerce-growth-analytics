# E-commerce Growth Analytics - Olist (Kanupriya Sharma)
Live portal: _add Streamlit URL after deploy_ | Repo CI: pipeline workflow

**Business question:** where does a marketplace lose customers, and is delivery performance the lever to fix first?

## What is inside
| Layer | Files |
|---|---|
| Clean / validate / load | `pipeline/clean.py`, `validate.py`, `load.py` (26 checks, 3% reconciliation) |
| SQL | `sql/duckdb/` (star schema, 10 analyses), `sql/mysql/` (local twin) |
| Statistics | `pipeline/stats.py` (Welch, Mann-Whitney, z-tests, logit), `experiment.py` (power, SRM, peeking) |
| Marketing | `pipeline/marketing.py` - SYNTHETIC channel/CAC layer, labelled |
| Portal | `app/` Streamlit, 10 pages incl. guarded SQL console |
| Tests / CI | `tests/` (21), `.github/workflows/pipeline.yml` |

## Reproduce
```
pip install -r requirements.txt
python -m pipeline.run_pipeline --demo      # synthetic demo data
# real data: place Kaggle Olist CSVs in data/raw/, delete data/raw/_DEMO_DATA_MARKER.txt
python -m pipeline.run_pipeline
streamlit run app/streamlit_app.py
pytest -q
```
Findings: fill from the real-data run (Day-by-day guide in `docs/DAILY_GUIDE.md`).
Data note: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licensed
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Raw CSVs are not committed. The files in `app/data/` are aggregates
derived from it and are shared under the same licence. The `mkt_*` files also contain synthetic marketing data.
