# Zippto Night Owl | Business Analytics
**India AI Open / AccioJob — Data Analyst (Build), Round 2**  
Participant: Luffaiar Mohammath

## Executive decision
Do not expand overnight delivery yet. Remove blanket free delivery and test paid,
tighter coverage in Bengaluru. Consolidate or pause the least viable coverage in
Hyderabad and Gurugram, subject to service-level and demand guardrails.

| Since launch (28 Sep–22 Nov 2026, IST) | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Gross average order value | ₹475.08 | ₹575.30 |
| On-time deliveries | 80.31% | 66.58% |
| Contribution / order | **−₹21.52** | **₹97.17** |
| Refunded GMV / gross GMV | 2.72% | 1.81% |

Total cleaned deliveries across 16 weeks: **316,981**. Night orders account for
16.89% of post-launch deliveries. The free-delivery group orders 0.746706 times
per assigned user vs 0.650129 for control (+14.85%, 95% CI +10.09% to +19.83%),
but loses variable contribution of ₹12.48 per assigned user compared with control.
The effect fades to effectively zero in week 16.

## Submission artifacts
- [Full report PDF](report/Zippto_Night_Owl_Report.pdf) — M1–M7, bonuses and all 12 answers with SQL.
- [One-page CFO memo](report/CFO_Memo.pdf).
- [12-question answer table](results/answers.md) (also [CSV](results/answer_table.csv)).
- [Executable SQL](sql/questions.sql) and [views/schema](sql/schema.sql).
- [Streamlit dashboard source](app.py); [offline dashboard](dashboard.html).
- [Data quality audit](results/data_quality.csv); [city mapping counts](results/city_aliases.csv).
- [City/band unit economics](results/unit_economics.csv).
- [Experiment metrics](results/experiment_metrics.csv), [balance](results/randomization.csv),
  [weekly novelty](results/weekly_experiment.csv), [adjusted sensitivity](results/adjusted_sensitivity.csv).
- [Day behaviour](results/day_behaviour.csv), [four-week forecast](results/forecast.csv),
  [forecast backtest](results/forecast_backtest.csv).

## 1. Run the dashboard immediately
The dashboard uses only precomputed aggregate results, not the organizer's raw files.
On Windows PowerShell, open the project folder in VS Code or terminal:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```
If virtual-environment activation is blocked, use `.venv\Scripts\python.exe -m pip install -r requirements.txt` then
`.venv\Scripts\python.exe -m streamlit run app.py`. macOS/Linux activation:
`source .venv/bin/activate`.

Alternatively, double-click **dashboard.html**: an offline, browser-based executive
dashboard with four filters, KPIs, trends and city/store drill-down. The Streamlit
app adds the experiment, forecast and a deterministic "ask the data" selector for
the 12 verified questions. It is not an open-ended LLM chatbot.

## 2. Reproduce all calculations
1. Download/extract the organizer's original `zippto_night_owl_v1.1.zip`.
2. Put the nine original files directly in `data/raw/` (e.g. `data/raw/orders.csv`).
   Do not nest another ZIP/folder. The raw data are deliberately Git-ignored.
3. Install the dependencies above (SQLite is built into Python).
4. Run:
```bash
python run_all.py
```
This produces `data/zippto.sqlite`, answer table and CSV outputs, public aggregate
dashboard data, offline HTML, PDFs and automated reconciliation checks. Run
`python tests/test_reconciliation.py` and `node tests/dashboard_smoke.js` separately
to repeat the numerical and offline-dashboard tests. Node is optional.

### SQL in DB Browser for SQLite
Open the generated `data/zippto.sqlite` in DB Browser for SQLite (or any SQLite client).
Copy a question from `sql/questions.sql` into the Execute SQL tab and run it. Views
are automatically created during data preparation. SQL is intentionally SQLite rather
than MySQL or DuckDB, because SQLite is portable and the queries were actually executed.

## 3. Metric definitions and decisions
- Night = 00:00 inclusive through 04:00 exclusive IST; all else day.
- Launch = 28 Sep 2026 00:00 IST. Observation end = 23 Nov 2026 00:00 exclusive.
- Convert only UTC legacy POS rows (+05:30); app rows are already IST.
  Normalize aliases to the canonical store city, assert canonical business-field
  equivalence, deduplicate by exact order ID (prefer app when repeated),
  then remove `is_test` and cancelled rows.
- Refund IDs have a `-R` suffix, link to the delivered parent and aggregate negative
  GMV as a positive refund amount. Attribute to original order, including observed
  refunds that happened just after the order observation window. Never count refunds
  as deliveries.
- Gross AOV = gross delivered GMV / delivered orders. Net GMV = gross less linked
  refunds. On-time requires delivered_minutes <= promised_minutes.
- Net revenue = 0.22 × (gross GMV − discount) + delivery fee. Margin = net revenue
  − hourly rider cost − ₹7 packaging − night store cost. Use the **complete calendar**
  of 16 enabled stores × 56 nights at ₹2,300 each, even if no orders. This dataset has
  zero empty store-nights. Any empty-store cost enters SQL totals separately from
  order allocations. The primary margin follows the literal cost sheet; a
  refund-adjusted sensitivity deducts 22% of refunded GMV.
- Dashboard repeat = customers with ≥2 delivered orders in the selected filters /
  customers with ≥1. Q8 is the night/since-launch version. Group filters before launch
  describe future assignment cohorts, not actual treatment.
- Experiment uses intention-to-treat, all 42,000 assigned users. Frequency and
  conversion include users with zero deliveries. Welch CIs use assigned-user
  outcomes; AOV and margin/order use user-clustered delta-method ratio intervals.
  HC1 covariate-adjusted sensitivity addresses chance pre-period imbalance.
  Conversion is delivered-night-order conversion, not checkout conversion.
  Margin/order attribution is descriptive; variable margin per assigned user is
  better for incremental treatment economics. Weekly tests are exploratory;
  forecast bands are approximate due to only eight post-launch weeks.

## 4. Publish the public submission
**These steps require your GitHub and Streamlit accounts.** No public link has yet been created.

1. In GitHub, create an empty **public** repository named `zippto-night-owl` now,
   after the brief unlock (do not initialize with README).
2. Open a terminal in this project folder and run:
```bash
git init -b main
git add .
git commit -m "Zippto Night Owl hackathon submission"
git remote add origin https://github.com/YOUR_USERNAME/zippto-night-owl.git
git push -u origin main
```
   If you already have a local Git history, check `git status` and `git remote -v`
   rather than reinitializing. Sign in when GitHub requests authentication.
   Do **not** upload raw files or the SQLite database unless the organizer confirms
   permission; the aggregate dashboard is sufficient for public viewing.
3. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with your GitHub
   account, choose **Create app**, select the public repository, branch `main`, and
   main file `app.py`. Deploy. There are no secrets or external DB setup.
4. Open your Streamlit URL in a private/incognito browser and confirm it works.
   The public repo's PDF file link is the report link. Copy the actual links into
   the hackathon submission form: public repository, report PDF, live dashboard.

## 5. Walkthrough preparation
- **Cleaning:** Why not `drop_duplicates()`? 1,133 exact copies vs 3,702 repeated
  order IDs. The extra 2,569 differ only by alias/time representation/source.
  Check normalization before dropping; don't confuse refund IDs with parents.
- **Margin:** Walk from ₹475.08 gross AOV to net revenue, subtract the rider and
  packaging, then the calendar store cost. Removing empty store-nights would
  bias margin upwards. Here the calendar has 896 active, zero empty store-nights.
- **Experiment:** A significant order-frequency lift is not evidence of profit.
  No clear conversion/AOV change; treatment reduces variable CM per user,
  novelty decays, and some baseline imbalance exists. Sensitivity is consistent,
  but no exposure logs and possible interference remain.
- **AI judgment:** AI drafted the pipeline and SQL; exact-row-only deduplication
  was an incorrect initial approach, corrected via ID and canonical-field checks.
  Numerical reconciliation, independent timestamp parsing, and a deliberately
  injected idle store-night test validate the results. The organizer answer key
  was not available. Review the code and personally reproduce the walkthrough.

## Project layout
```
app.py                         Streamlit dashboard
dashboard.html                 self-contained offline dashboard
dashboard_data/dashboard.json  public aggregate views (810 combinations)
data/README.md                 source data placement
sql/                           SQLite questions and views
src/                           reproducible Python modules
results/                       verified outputs, statistical tables and SQL answers
report/                        report PDF + one-page CFO memo
tests/                         reconciliation + offline dashboard smoke tests
run_all.py                     end-to-end runner
```
