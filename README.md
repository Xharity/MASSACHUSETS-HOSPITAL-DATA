# Massachusetts General Hospital Analytics (2011 to 2022)

**Charity Umoh, Business Analyst | Business Intelligence**

An eleven year review of **27,891 encounters for 974 patients** and **$101.5m in claim costs**. I modelled the records as a star schema, answered each question with SQL, reconciled every reported figure in Python, and wrote it up as a three page brief, delivered as an editable PowerPoint file.

**The questions:** who keeps coming back to hospital, and who pays for the care?

Source: Maven Analytics Hospital Patient Records, January 2011 to February 2022.

![Executive brief, page 1](images/brief_page1.png)

[Download the full brief (PowerPoint, editable)](report/executive_brief.pptx)

---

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

## How I built it

| Layer | What it does | Files |
|---|---|---|
| **Database** | Star schema in DuckDB: `fact_encounter` (27,891 rows) and `fact_procedure` (47,701 rows) with `dim_patient`, `dim_payer` and `dim_date` | [`sql/01_create_schema.sql`](sql/01_create_schema.sql), [`sql/02_load_from_staging.sql`](sql/02_load_from_staging.sql) |
| **SQL** | 15 views, one per question, using CTEs and window functions (`LAG` for inpatient returns within 30 days, `RANK`, `NTILE`, `MEDIAN`, `FILTER`) | [`sql/03_analysis_views.sql`](sql/03_analysis_views.sql) |
| **Data quality** | 9 checks: 6 blocking (row counts, cost reconciliation, coverage above cost, dates), 3 flags | [`sql/04_data_quality_checks.sql`](sql/04_data_quality_checks.sql) |
| **Python** | Build pipeline, 86 figure reconciliation, charts, data model diagram, brief (HTML preview and PowerPoint) | [`python/`](python/) |
| **Power BI** | Model export, DAX measures (coverage rate, inpatient returns within 30 days, cost rank), theme and layout | [`powerbi/`](powerbi/) |

![Data model](images/model_mgh.png)

My original Power BI dashboard for this dataset is kept for comparison: [`images/original_dashboard.png`](images/original_dashboard.png).

### Run it

```bash
pip install duckdb pandas matplotlib playwright
cd python
python build_database.py      # builds data/mgh.duckdb, runs quality checks, exports data/model/*.csv
python validate_findings.py   # 86 figures; exits 1 on any mismatch
python make_charts.py
python draw_data_model.py     # Power BI model view style, needs Playwright + Chrome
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
