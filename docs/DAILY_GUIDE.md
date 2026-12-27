# Daily project guide (27 Dec 2026 - 14 Feb 2027)
One project task per day, matched to the topic studied that day. Milestones: P0 (2 Jan), M1 (10 Jan), M2 (17 Jan), M3 (24 Jan), M4 (31 Jan), v1.0 (Sat 6 Feb).

- **Compare** means: write your own version first, then check it against the version already in this repo, and explain any difference.
- **Claude may write it?** "No" means Kanupriya writes it. Setup help, errors after 15 minutes, reviews and quizzes are always fine.
- **Extra** tasks are optional. Do them only if the week is on track.
- Never cut: the SQL model, the validated pipeline, one dashboard, the memo and the README.

## Week 1: SQL
| Date | Task | Done when | Claude may write it? |
|---|---|---|---|
| Sun 27 Dec | Install the tools, run the pipeline on real Olist data, reset the MySQL password, load `raw_customers` and `raw_orders` into a MySQL schema called `olist` | Portal shows real data; both tables are in MySQL | Yes |
| Mon 28 Dec | Load `raw_order_items` and `raw_order_payments`; write one JOIN with GROUP BY: orders and revenue by order status | Query runs and you can explain each line | No |
| Tue 29 Dec | Load `raw_order_reviews`, `raw_products` and `raw_sellers`; use ROW_NUMBER to keep the latest review per order | Result has 98,673 rows, like the pipeline | No |
| Wed 30 Dec | Load the category translation table; use LAG for month-on-month order growth | Monthly orders match `app/data/monthly_kpis.csv` | No |
| Thu 31 Dec | Use MySQL date functions to calculate delivery days and late orders by month | Late rate matches `app/data/monthly_kpis.csv` (+/- rounding) | No |
| Fri 1 Jan | Run EXPLAIN on 2 Olist joins, add an index, run it again; write what changed in `docs/explain_notes.md` | Before and after are saved | No |
| Sat 2 Jan | P0: compare MySQL row counts with the CSV files for all 8 tables; run `sql/mysql/10_schema_and_cohort.sql` and compare it with `app/data/cohort_retention.csv` | Counts match and any cohort differences are explained | No |
| Sun 3 Jan | Review: explain 3 EXPLAIN plans aloud; push the week's work | Week 1 is on GitHub | Yes |

## Week 2: Python and the SQL model (M1)
| Date | Task | Done when | Claude may write it? |
|---|---|---|---|
| Mon 4 Jan | M1.1: staging views and a data dictionary in `sql/mysql/10_staging.sql` | Every column you use has a description | No |
| Tue 5 Jan | M1.2: star schema in `sql/mysql/20_star_schema.sql`; compare with `sql/duckdb/10_star_schema.sql` | You can say the grain of each table | No |
| Wed 6 Jan | M1.3: monthly cohort retention in `sql/mysql/30_cohort_retention.sql`; compare | Month-1 retention is 0.45% | No |
| Thu 7 Jan | M1.4: RFM segments in `sql/mysql/40_rfm.sql`; compare | Segment sizes match, or you can explain why not | No |
| Fri 8 Jan | M1.5: notebook `notebooks/01_sql_vs_polars_validation.ipynb`: repeat cohort and RFM in Polars | Python and SQL agree | No |
| Sat 9 Jan | M1.6: SQL tests for row counts and revenue (within 3% of payments); 2-page insight summary | Tests pass and the summary uses real numbers | No |
| Sun 10 Jan | Run all SQL on a fresh schema, then tag v0.1 | v0.1 is on GitHub | Yes |

## Week 3: Metrics and pipeline (M2)
| Date | Task | Done when | Claude may write it? |
|---|---|---|---|
| Mon 11 Jan | M2.1: GMV, AOV, repeat rate, late rate and review score by month in `sql/mysql/50_ecom_metrics.sql`; compare | Matches `app/data/monthly_kpis.csv` | No |
| Tue 12 Jan | M2.2: order funnel and cancellation rate by category in `sql/mysql/60_funnel.sql`; compare | Funnel matches `app/data/funnel.csv` | No |
| Wed 13 Jan | M2.3: read `pipeline/clean.py` line by line, rewrite the reviews section from memory, then compare | You can explain every cleaning rule | No |
| Thu 14 Jan | M2.4: load only new or changed rows into MySQL (upsert); add 3 validation checks of your own | Running it twice adds no duplicates | No |
| Fri 15 Jan | M2.5: one pytest for each new check; add a weekly schedule to the GitHub Actions workflow | Tests are green on GitHub | Yes |
| Sat 16 Jan | M2.6: review the SYNTHETIC marketing layer and write its assumptions in the README | README says clearly that it is synthetic | No |
| Sun 17 Jan | Review the pipeline end to end, then tag v0.2 | v0.2 is on GitHub | Yes |

## Week 4: Power BI (M3)
| Date | Task | Done when | Claude may write it? |
|---|---|---|---|
| Mon 18 Jan | M3.1: connect Power BI to MySQL or the exports, build a Date table, set data types | Data loads without errors | Yes |
| Tue 19 Jan | M3.2: star schema relationships (one-to-many, single direction); draw the model for the README | Model diagram is saved | No |
| Wed 20 Jan | M3.3: 8 core DAX measures | Each measure matches your SQL | No |
| Thu 21 Jan | M3.4: 6 DAX measures for time comparison, share of category, and new vs returning | 14 measures in total | No |
| Fri 22 Jan | M3.5: 6 DAX measures for ranking, retention and LTV; one row-level security role | 20 measures; the role is tested | No |
| Sat 23 Jan | M3.6: 3 pages: Executive, Category and delivery, Customers; fix the slowest visual | Screenshots are in `powerbi/` | No |
| Sun 24 Jan | List the measures in `powerbi/README.md`, ask one person to review, tag v0.3 | v0.3 is on GitHub | Yes |

## Week 5: Statistics and A/B testing (M4)
| Date | Task | Done when | Claude may write it? |
|---|---|---|---|
| Mon 25 Jan | M4.1: write hypothesis H1 (late delivery lowers review scores and 90-day repeat purchase) and pull the data in `sql/mysql/70_late_delivery.sql` | Hypothesis is written before looking at results | No |
| Tue 26 Jan | M4.2: review score and repeat rate, late vs on time, with 95% confidence intervals | You can say in words what a CI means | No |
| Wed 27 Jan | M4.3: run the z-test and Welch t-test; compare with `pipeline/stats.py`, which counts any later repeat instead of 90 days | 3-sentence business reading is written | No |
| Thu 28 Jan | M4.4: design the free-shipping test: metric, guardrail, smallest effect worth finding, sample size, runtime | 1-page design is written | No |
| Fri 29 Jan | M4.5: simulate the test 1,000 times; show peeking and a sample ratio check; compare with `pipeline/experiment.py` | You can explain why peeking is a problem | No |
| Sat 30 Jan | M4.6: LTV/CAC and ROAS by SYNTHETIC channel. Extra 1: is the late-delivery effect still there within the same state and similar distance? | `docs/stats_notes.md` is written in your own words | No |
| Sun 31 Jan | Tag v0.4. Extra 2: estimate repeat orders lost to late delivery, with assumptions. Extra 3: list the sellers behind the most late orders | v0.4 is on GitHub | No |

## Week 6: Publish (M5)
| Date | Task | Done when | Claude may write it? |
|---|---|---|---|
| Mon 1 Feb | M5.1: full README: Problem, Dataset, Method, Findings, Skills, How to reproduce | README has real numbers only | No |
| Tue 2 Feb | M5.2: 1-page memo draft: decision, 3 findings, 3 recommendations, risks | Draft is in `docs/` | No |
| Wed 3 Feb | M5.3: final memo as PDF. AWS lab: billing alert first, then S3 upload and one Athena query, then delete everything | Memo is final; `docs/aws_lab.md` shows the clean-up | No |
| Thu 4 Feb | M5.4: deploy the portal on Streamlit Community Cloud; write a 1-page AI workflow note | Public link works on a phone | Yes |
| Fri 5 Feb | M5.5: landing page `docs/index.html` on GitHub Pages; add repo topics and description; fill `app/links.json` | Every link opens in a private window | Yes |
| Sat 6 Feb | M5.6: record a 2-3 minute walkthrough, add the project to CV and LinkedIn, tag v1.0 | v1.0 is released | No |
| Sun 7 Feb | Confirm AWS is empty and click every public link | AWS shows 0 USD; no broken links | Yes |

## Week 7: Polish and practise
| Date | Task | Done when | Claude may write it? |
|---|---|---|---|
| Mon 8 Feb | Add "Limitations and next steps" to the README | Section is on GitHub | No |
| Tue 9 Feb | Send the project to 2 reviewers and log 3 issues from each | Feedback is written down | No |
| Wed 10 Feb | Fix the feedback that matters most | Fixes are pushed | Yes |
| Thu 11 Feb | Present the project in 2 minutes to someone | You did it without notes | No |
| Fri 12 Feb | Explain every portal page aloud, and note weak spots | Weak spots are listed | No |
| Sat 13 Feb | Freeze the project and check all links | No open problems | Yes |
| Sun 14 Feb | Final review: what you built, learned and would do next | Notes are written | No |
