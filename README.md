# Zippto Night Owl

**India AI Open · Data Analyst** &nbsp; | &nbsp; Four cities · 42,000 assigned customers · 16 weeks of orders

**Author:** Minhazuddin Ahmed

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://zipptonightowlreport.streamlit.app/)


**End the blanket fee waiver and test paid nights city by city.** Over eight weeks the night service lost ₹631,513.43 after store costs. Waiving the fee raised night orders per assigned user by 14.85% but reduced night contribution before shared costs by ₹12.48 per assigned user. The experiment identifies the effect of the offer. The value of opening a store overnight remains a separate decision.

[Read the report](report/Zippto_Night_Owl.pdf) · [One-page CFO memo](report/CFO_memo.pdf) · [12 answers and queries](report/Answer_table.pdf) · [Answer CSV](outputs/answers.csv)

![Weekly free-delivery lift fell from 36.6% to roughly zero. All four cities lost money per night order, ranging from ₹1.77 in Bengaluru to ₹52.14 in Hyderabad.](report/decision.png)

## What changes the decision?

| Business question | Evidence | Implication |
|---|---|---|
| Can stores cover their night costs? | 32.75 orders per store-night at ₹48.71 before store costs. Break-even is 47.22 orders at that mix. | Keep the ₹25 fee in Bengaluru and test a smaller service area elsewhere. Confirm that fixed costs can actually be saved. |
| Did the waiver build a habit? | The lift fell from 31.9% in weeks 1–2 to 3.7% in weeks 7–8. The latter interval includes zero. | Measure retention beyond the offer before treating repeat purchases as a durable habit. |
| Are night deliveries faster? | 80.31% met the 15-minute promise. Only 28.35% met the same ten-minute benchmark used during the day. | Track actual minutes and cancellations when testing store consolidation. |

## Explore the data

Open `Dashboard.html` in a browser after downloading it for an offline view with city, band, week and assignment filters. Select a city, then a store to drill down. The Streamlit version includes the experiment results, a local question interface and downloadable PDFs. From an environment with the packages in `requirements.txt`, run the following command.

```bash
python -m streamlit run app.py
```

The app reads aggregate outputs only. The default night view shows 29,343 orders, ₹13,940,154.26 GMV, ₹475.08 AOV, −₹21.52 contribution per order, 85.72% repeat and 80.31% on time. Each slice recomputes distinct buyers and repeaters. Weekly repeat rates cannot be averaged to obtain the overall rate.

Ask a single question such as “Rank cities by night margin”, “Week 3 day AOV in Mumbai for control”, “experiment lift” or “forecast”. This is a rules-based lookup. Check the returned scope. It uses the words in the question independently of the screen filters, supports one metric per question, and cannot answer arbitrary business questions. No external service receives the data.

## Reproduce the work

Use the unzipped [official v1.1 challenge data](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip). The source checksums are in [inputs.csv](outputs/inputs.csv). The raw files and row-level database are excluded. The included report describes this snapshot. If using another dataset, review every narrative claim and all date and cost assumptions.

The core build and independent checks use Python and its SQLite library. The rest uses the packages in `analysis-requirements.txt`. The tested local interpreter was Python 3.14. Set the data path to the directory containing orders.csv.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r analysis-requirements.txt
DATA=../1797833337810-zippto_night_owl_v1.1
python scripts/build.py "$DATA"
python scripts/verify.py "$DATA"
python scripts/analysis.py
python scripts/cube.py
python scripts/preview.py
python scripts/test_dashboard.py
python scripts/report.py
python scripts/figure.py
```

With Node.js installed, `node scripts/test_preview.js` also tests the embedded dashboard logic. To inspect the answers interactively, use `sqlite3 -readonly -header -column local/zippto.sqlite < sql/03_answers.sql`.

## How the analysis works

| Question | Implementation and evidence |
|---|---|
| What changed during cleaning? | [Clean SQL](sql/01_clean.sql), [audit SQL](sql/04_audit.sql), [waterfall](outputs/waterfall.csv), [issue counts](outputs/audit.csv), [city mapping](outputs/city_mapping.csv), [validation checks](outputs/checks.csv) |
| How are fixed costs treated? | [Ledger](sql/02_economics.sql), [city and band summary](outputs/economics.csv), [observed hours](outputs/hourly.csv), [store-night coverage](outputs/store_nights.csv) |
| Can the 12 answers be reproduced? | [Queries](sql/03_answers.sql) and [independent Python verification](scripts/verify.py) with Decimal arithmetic and an empty-night fixture |
| Was the fee waiver effective? | [Customer outcomes](sql/06_users.sql), [analysis](scripts/analysis.py), [balance](outputs/balance.csv), [experiment](outputs/experiment.csv), [adjusted results](outputs/adjusted.csv), [weekly results](outputs/weekly.csv) |
| Does the offer create daytime demand? | [Daytime association](outputs/day_association.csv) and randomized daytime comparison in [experiment results](outputs/experiment.csv) |
| What should operations test? | [Paid-delivery scenario](outputs/paid_scenario.csv), [promised versus actual speed](outputs/service.csv), [shorter hours](outputs/shorter_hours.csv) |
| What might demand look like in four weeks? | [Forecast](outputs/forecast.csv), [rolling tests](outputs/backtests.csv), [scores](outputs/forecast_scores.csv) |
| Where did AI help and fail? | Report page 8 covers the incorrect percentage on a small change, the correction and the checks. |

### Accounting conventions

- The 16 weeks run from 3 August to 22 November 2026. The launch was at 00:00 IST on 28 September. Convert legacy UTC first. Night runs from midnight up to but excluding 04:00 IST.
- Use one delivered order per order ID after normalizing equivalent timestamps and city labels. Strip the terminal `-R` from negative refund events for matching. Count each delivery once and assign the credit to its original purchase.
- GMV is gross. Net GMV deducts refunds. The cost note defines net revenue as `0.22 × (GMV − discount) + delivery fee`. A sensitivity column also reverses goods margin on refunds. The primary estimate follows the written cost sheet.
- Every enabled store costs ₹2,300 per night. Divide each store-night bill among its deliveries. Keep an empty night's full expense in the ledger. All 896 store-nights in this dataset had orders. The dashboard export deliberately checks that fact because it allocates expenses to delivered orders.
- Rider cost follows local placement hour. The fee experiment uses customer assignment. Store costs are shared across arms. The policy comparison uses variable contribution per assigned user for a fixed store schedule. Allocated results describe accounting under the observed mix.

### Statistical interpretation

The eight-week order rate uses all 42,000 assigned users. Conversion is the share with any delivered night order. For each arm and ratio of totals, estimate the variance from customer-level values of `(numerator − ratio × denominator) / mean(denominator)`, divided by the number of users. Add arm variances for the difference. Log-scale intervals describe relative lift. Conversion effects are in percentage points. AOV and orders per buyer can reflect a changing buyer mix.

The experiment table includes two-sided asymptotic p-values, pointwise 95% intervals and Holm-adjusted p-values over 15 displayed contrasts. Extremely small p-values are floored at 1e-300. Weekly charts are exploratory. The early-to-late comparison first takes each user's change, preserving dependence over time. The adjustment check uses centered pre-treatment covariates, treatment interactions and HC2 standard errors. Service spillovers across users would weaken independence.

The forecast compares four simple rules at common rolling origins. Its stress range reflects the largest observed miss, with only one four-week backtest. Changes to hours, fees or store capacity can invalidate it.
