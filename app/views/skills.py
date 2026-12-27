import streamlit as st
from lib import banner, link_or_todo

banner(); st.title("Skills map")
st.caption("Each skill points to the file, page or artefact that proves it.")
rows = [
 ("SQL (joins, CTEs, window functions, cohort/RFM)", "sql/duckdb/10_star_schema.sql, 20_analytics.sql; MySQL versions in sql/mysql/", "Cohort retention, RFM, SQL console pages"),
 ("Data modelling (star schema, grain)", "dim_customer / fact_orders / fact_order_items", "Pipeline page"),
 ("Python + polars ETL", "pipeline/clean.py, load.py", "Cleaning log"),
 ("Data validation / reconciliation", "pipeline/validate.py (26 checks, 3% rule)", "Pipeline & data quality"),
 ("Automation and testing", "pipeline/run_pipeline.py, tests/, .github/workflows/pipeline.yml", "GitHub Actions badge in README"),
 ("Statistics (Welch, Mann-Whitney, z-test, logit, CIs)", "pipeline/stats.py", "Delivery & hypothesis test"),
 ("Experimentation (power, SRM, peeking)", "pipeline/experiment.py", "A/B simulation page"),
 ("E-commerce and marketing analytics (CAC, ROAS, LTV:CAC)", "pipeline/marketing.py (synthetic, labelled)", "Unit economics page"),
 ("BI (Power BI, DAX)", "powerbi/ folder: .pbix in Releases, screenshots, DAX list", "Power BI link below"),
 ("Cloud (AWS)", "docs/aws_lab.md: S3 upload + Athena query, then delete", "README"),
 ("AI-assisted workflow (Claude Code)", "CLAUDE.md + docs/ai_workflow.md: prompts used, what was verified by hand", "README"),
 ("Communication", "docs/memo.md (1 page), Loom walkthrough", "Links below"),
]
st.dataframe({"Skill": [r[0] for r in rows], "Evidence in repo": [r[1] for r in rows], "Where to see it": [r[2] for r in rows]}, width="stretch", hide_index=True)
st.subheader("Links")
c = st.columns(3)
with c[0]: link_or_todo("GitHub repository", "github_repo"); link_or_todo("Power BI .pbix (Release)", "powerbi_pbix_release")
with c[1]: link_or_todo("Power BI screenshots", "powerbi_report_screenshots"); link_or_todo("Looker Studio dashboard", "looker_studio")
with c[2]: link_or_todo("Loom walkthrough", "loom_walkthrough"); link_or_todo("Resume (PDF)", "resume_pdf")
