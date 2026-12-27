# Daily build guide (27 Dec 2026 - 14 Feb 2027)
Rule: 45-60 minutes of portal work per day, inside Block 2 of your daily plan. Finish the day's "Done when" line, commit, tick the tracker.
Dates match your v4 plan. Flagship v1.0 = Sat 6 Feb. Buffer = 7-13 Feb (contingency tag Sat 13 Feb).

| Date | Task | Done when |
|---|---|---|
| Sun 27 Dec | Install Python 3.12, Git, VS Code, Claude Code. Unzip this repo, `pip install -r requirements.txt`, run `python -m pipeline.run_pipeline --demo`, `pytest -q`, `streamlit run app/streamlit_app.py` | Portal opens locally with the demo banner |
| Mon 28 Dec | Create GitHub account/repo `olist-ecommerce-growth-analytics`; push; read pipeline/clean.py line by line | Repo public, CI badge green |
| Tue 29 Dec | Kaggle: download real Olist dataset (free account). Put CSVs in data/raw/, delete demo marker | 8 files in data/raw |
| Wed 30 Dec | Run pipeline on real data. Fix any validation failures yourself (do not loosen thresholds without a written reason) | 26/26 pass or documented warns |
| Thu 31 Dec | Install MySQL 8 + Workbench; import raw CSVs; run sql/mysql/10_schema_and_cohort.sql | Cohort table matches app/data/cohort_retention.csv (+/- rounding) |
| Fri 1 Jan | Port star schema + funnel + RFM to MySQL (ask Claude Code to draft, you review) | 3 more .sql files in sql/mysql |
| Sat 2 Jan | Week-1 checkpoint: README skeleton (Problem, Dataset, Method, Findings placeholder), push | README renders on GitHub |
| 4-9 Jan | One analytics query per day, written by hand first in SQL practice, then compared with sql/duckdb version: monthly KPIs, funnel, delivery by state, category, seller scorecard, review vs lateness | Each query explained aloud in 2 min |
| 11-16 Jan | Pipeline hardening: add 3 new validation checks of your own, a pytest for each, run_pipeline logging to file, scheduler note (cron / GitHub Actions schedule) | pytest green, tag v0.2 |
| 18-23 Jan | Power BI Desktop (Windows): connect to MySQL or CSV exports, build 4 pages, 20 DAX measures, RLS by state. Screenshot each page into powerbi/ | powerbi/README.md lists measures; screenshots in repo |
| 25-30 Jan | Rewrite stats.py findings in your words; add a chart per test; extend experiment.py with your own scenario; tag v0.4 | docs/stats_notes.md written without AI |
| 1 Feb | README full: Problem, Dataset, Method, Findings (real numbers), Skills used, How to reproduce | README final |
| 2 Feb | docs/memo.md 1 page: recommendation + risks + next steps | Memo PDF in repo |
| 3 Feb | AWS free-tier lab: S3 upload + Athena query; billing alert; delete resources; docs/aws_lab.md | Screenshot + cleanup confirmed |
| 4 Feb | Deploy: push app/data to GitHub, deploy on Streamlit Community Cloud (main file app/streamlit_app.py); fill app/links.json | Public URL works on phone |
| 5 Feb | Loom 5-min walkthrough (script in plan); GitHub Pages landing optional | Link in links.json |
| Sat 6 Feb | CV "PROJECTS" line, LinkedIn Featured, tag v1.0 | v1.0 released |
| 7-13 Feb | Buffer + polish + interview rehearsal on this project | You can explain every page without notes |
