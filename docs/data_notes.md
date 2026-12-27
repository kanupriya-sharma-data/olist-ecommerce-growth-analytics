# Data notes

Decisions made while working with the real Olist data, and why.

## 27 Dec 2026: first run on real data
- All 26 validation checks passed. No thresholds were changed.
- Reviews: 99,224 raw rows became 98,673, because only the latest review per order is kept.

## 27 Dec 2026: month-1 retention is weighted by cohort size
- **Problem:** the portal averaged the monthly cohorts equally and showed 5.20%. The December 2016 cohort has one customer, who bought again in January 2017, so that cohort scored 100% and pulled the average up.
- **Decision:** divide all returning customers by all customers: 429 / 94,990 = 0.45%. Every customer counts once.
- **Limitation:** the August 2018 cohort (6,209 customers) has almost no follow-up, because the data has only one valid order in September 2018. Leaving that cohort out gives 0.48%.

## Months to ignore when reading trends
- September 2016 (2 valid orders), December 2016 (1) and September 2018 (1) are incomplete. There are no valid orders in November 2016.
