# Massachusetts General Hospital Analytics (2011 to 2022)

**Charity Umoh, Business Analyst | Business Intelligence**

**Power BI | Power Query | DAX | SQL | Python**

An eleven year review of **27,891 encounters for 974 patients** and **$101.5m in claim costs**, built for the hospital's executive team. I cleaned and prepared the records, modelled them as a star schema in Power BI with DAX measures and designed the report pages. I answered each question with SQL, reconciled every reported figure in Python, and wrote the findings up as a three page brief, delivered as an editable PowerPoint file.

**The questions:** who keeps coming back to hospital, and who pays for the care?

Source: Maven Analytics Hospital Patient Records, January 2011 to February 2022.

![Executive brief, page 1](images/brief_page1.png)

[Download the full brief (PowerPoint, editable)](report/executive_brief.pptx)

---

## Project overview

The executive team needed a clear view of the hospital's recent performance: how many patients it sees, who comes back as an inpatient within 30 days, what care costs and how much of that cost payers cover. The goal is a short report leaders can act on, backed by numbers that can be traced to the source records.

## Tools and technologies

| Stage | Tools |
|---|---|
| Data source | Four CSV extracts: encounters, patients, payers and procedures |
| Data cleaning and preparation | Python (pandas), SQL, Power Query |
| Data model | Star schema: two fact tables and three dimension tables |
| Measures | DAX |
| Visualisation | Power BI report pages, theme and layout; three page PowerPoint brief |
| Validation | SQL data quality checks and a Python script that recalculates every reported figure |

## Data cleaning and preparation

1. Converted encounter and procedure start and stop times to date and time values and removed the time zone, so stay lengths and the gaps between stays calculate correctly.
2. Calculated the length of every encounter in hours.
3. Replaced gender codes with Male and Female, renamed NO_INSURANCE to No insurance, and grouped the ten payers into Government, Commercial and Uninsured.
4. Calculated each patient's age at death or at their last encounter, and grouped ages into bands.
5. Kept encounters with no recorded reason and labelled them "No reason recorded", so the gap stays visible instead of disappearing from the totals.
6. Built a date table from January 2011 to December 2022.
7. Ran nine data quality checks before loading the model. Six must pass: row counts match the source files, claim cost reconciles to the dollar, no coverage above claim cost and no encounter ending before it starts. Three are flagged for the reader: 143 overlapping inpatient stays, 4,586 commercial encounters with no coverage recorded, and only five weeks of 2022.

## Power BI

| Part | What I built | Files |
|---|---|---|
| Power Query | Loads the five cleaned model tables with the correct data types | [`data/model/`](data/model/) |
| Data model | Star schema: `fact_encounter` and `fact_procedure` share the patient and date dimensions; the link from procedures to encounters is kept inactive so filters have one path | [`images/model_mgh.png`](images/model_mgh.png) |
| DAX measures | Claim cost, payer coverage, coverage rate, uninsured share, repeat care patients, inpatient returns within 30 days, patient cost rank | [`powerbi/measures.dax`](powerbi/measures.dax) |
| Report | Two pages, patients and care, then cost and coverage: six KPI cards above one tall visual and a 2 × 2 grid, each visual with its insight below it | [`powerbi/dashboard_layout.md`](powerbi/dashboard_layout.md) |
| Theme | Navy and teal, with red kept for problem areas only | [`powerbi/theme_mgh.json`](powerbi/theme_mgh.json) |

![Data model](images/model_mgh.png)

My original Power BI dashboard for this dataset:

![Original Power BI dashboard](images/original_dashboard.png)

## Analysis areas

1. How many patients the hospital sees, and how encounters changed year by year.
2. Which care settings carry the activity and which carry the cost.
3. How many inpatient stays begin within 30 days of a previous discharge, and which patients they come from.
4. The age and gender profile of patients, and the most frequent reasons for care.
5. Claim cost and payer coverage by payer and payer type, and how concentrated cost is among patients.
6. Which procedures carry the most cost.

## What the data shows

| Theme | Finding | Evidence |
|---|---|---|
| Inpatient returns within 30 days | Five patients accounted for about half | 409 inpatient stays began within 30 days of the same patient's previous discharge, among 29 patients; the top five account for 50.9% |
| Missing reasons | Most returns cannot be explained yet | 81% have no admission reason recorded; 22 of the 29 patients were 65 or older |
| Repeat care | Most repeat activity was across care settings | 854 patients (88%) had more than one encounter of any kind |
| Encounters by year | Steady, with two single year spikes | 2,228 to 2,519 a year from 2015 to 2020; 2014 had 1,103 extra procedure visits, 2021 had 1,001 vaccination visits |
| Patients | An older population | 57% were 65 or older at their last record; 369 were 80 or older |
| Coverage | Recorded payer coverage was less than a third | $31.1m of $101.5m (30.6%); $70.4m without recorded payer coverage |
| Uninsured care | The largest single block of cost | $49.3m, 48.5% of claim cost, across 262 patients |
| Commercial payers | Coverage looks missing | Five payers show almost no coverage on $14.1m of claims; Blue Cross Blue Shield covered 69.1% |
| Concentration | Cost sits with few patients | The costliest 10% of patients account for 70.5% of claim cost; the top ten alone 30.6% |
| Urgent care | Expensive and poorly covered | 13% of encounters, 23% of claim cost, 13.1% covered |
| Procedures | One procedure dominates | Electrical cardioversion: $35.8m, 34% of procedure cost |

## Proposed actions

1. **Review the five patients with the most returns first.** Classify planned and unplanned returns, then report the unplanned rate using a defined denominator.
2. **Check how admission reasons are captured.** Report the share of inpatient records with a completed reason field.
3. **Start with urgent care on coverage.** Assess whether eligible uninsured patients are being connected to coverage; uninsured urgent care accounted for $19.4m.
4. **Reconcile the commercial claims.** Check a sample against billing and payment records to distinguish missing payment data from claims with no payment.
5. **Review the main cost drivers.** Track recurring costly encounters separately from single episodes.

![Executive brief, page 2](images/brief_page2.png)

![Executive brief, page 3](images/brief_page3.png)

---

## How I validated it

| Layer | What it does | Files |
|---|---|---|
| **Database** | Star schema in DuckDB: `fact_encounter` (27,891 rows) and `fact_procedure` (47,701 rows) with `dim_patient`, `dim_payer` and `dim_date` | [`sql/01_create_schema.sql`](sql/01_create_schema.sql), [`sql/02_load_from_staging.sql`](sql/02_load_from_staging.sql) |
| **SQL** | 15 views, one per question, using CTEs and window functions (`LAG` for inpatient returns within 30 days, `RANK`, `NTILE`, `MEDIAN`, `FILTER`) | [`sql/03_analysis_views.sql`](sql/03_analysis_views.sql) |
| **Data quality** | 9 checks: 6 blocking, 3 flags | [`sql/04_data_quality_checks.sql`](sql/04_data_quality_checks.sql) |
| **Python** | Cleaning and build pipeline, recalculation of all 86 reported figures from the raw files, charts and the brief | [`python/`](python/) |

### Run it

```bash
pip install duckdb pandas matplotlib playwright
cd python
python build_database.py      # builds data/mgh.duckdb, runs quality checks, exports data/model/*.csv
python validate_findings.py   # 86 figures; exits 1 on any mismatch
python make_charts.py
python draw_data_model.py     # Power BI model view style, needs Playwright and Chrome
python build_brief.py         # HTML preview + report/brief_content.json
python render_brief.py        # page images for this README
node build_pptx.js            # report/executive_brief.pptx (needs pptxgenjs and sharp)
```

### Data notes

- An **inpatient return** is an inpatient stay that starts within 30 days of the same patient's previous inpatient discharge. 143 stays start before the previous stay ends; I left these out of the count. I report the 409 returns as a count rather than a rate until the right denominator is agreed.
- **Repeat care** means more than one encounter of any kind. My original dashboard labelled these 854 patients as readmitted; this version separates the two.
- **$70.4m** is claim cost without recorded payer coverage. Patient payment and written off amounts would be needed to establish the final balance.
- Five commercial payers (Humana, Aetna, UnitedHealthcare, Cigna and Anthem) record almost no coverage, which looks like a gap in the data rather than claims that were truly unpaid.
- The data ends on 5 February 2022, so 2022 is left out of the yearly chart.
- Most ambulatory, outpatient and urgent care visits last 15 minutes (median); the average is pulled up by a few long records.
