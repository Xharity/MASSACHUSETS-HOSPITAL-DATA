# Massachusetts General Hospital Analysis (2011 to 2022)

## Project Overview

The objective of this project is to give the hospital's executive team a clear view of its performance. I wanted to answer two main questions: who keeps coming back to hospital, and who pays for the care. This covers how many patients the hospital sees, who returns as an inpatient within 30 days, what care costs and how much of that cost payers cover.

The data covers 27,891 encounters for 974 patients and $101.5m in claim costs, from January 2011 to February 2022.

![Dashboard](images/brief_page1.png)

[Download the full brief as an editable PowerPoint file](report/executive_brief.pptx)

## Scope of the Project

### Data Collection

The dataset is the Hospital Patient Records data from Maven Analytics: four CSV files for encounters, patients, payers and procedures. It includes patient demographics, encounter types and reasons, start and stop times, claim costs and payer coverage.

### Tools and Technologies

Data Source: Four CSV files

ETL Tools: Power Query, SQL (DuckDB) and Python for data preparation

Data Modelling: Star schema with two fact tables (encounters and procedures) and three lookup tables

Visualization Tool: Power BI, with a three page brief delivered as an editable PowerPoint file

### Data Cleaning and Transformation

1. Changed the encounter and procedure start and stop times to date and time values and removed the time zone, so stay lengths and the gaps between stays calculate correctly.
2. Calculated the length of every encounter in hours.
3. Replaced the gender codes with Male and Female, renamed NO_INSURANCE to No insurance, and grouped the ten payers into Government, Commercial and Uninsured.
4. Calculated each patient's age at death or at their last encounter, and grouped ages into bands.
5. Kept encounters with no recorded reason and labelled them "No reason recorded", so the gap stays visible instead of disappearing from the totals.
6. Built a date table from January 2011 to December 2022.
7. Ran nine data quality checks before building the report. Six must pass: row counts match the source files, claim cost agrees to the dollar, no coverage above claim cost, and no encounter ending before it starts.
8. Three issues are flagged for the reader: 143 overlapping inpatient stays, 4,586 commercial encounters with no coverage recorded, and only five weeks of data for 2022.

### Analysis Areas

How many patients does the hospital see, and how did encounters change year by year?

Which care settings carry the activity, and which carry the cost?

How many inpatient stays begin within 30 days of a previous discharge, and which patients do they come from?

What is the age and gender profile of patients, and what are the most frequent reasons for care?

How much do payers cover, by payer and payer type, and how concentrated is cost among patients?

Which procedures carry the most cost?

### Key Metrics

Total encounters and patients

Claim cost, payer coverage and coverage rate

Uninsured share of claim cost

Patients with repeat care

Inpatient returns within 30 days

Patient cost rank

### Power BI Features I Used

Data Modelling: star schema where `fact_encounter` and `fact_procedure` share the patient and date tables. The link from procedures to encounters is kept inactive so filters have one path.

DAX: measures for claim cost, payer coverage, coverage rate, uninsured share, repeat care patients, inpatient returns within 30 days and patient cost rank.

Report Design: two pages, patients and care and then cost and coverage, with six KPI cards at the top and each visual in its own box with the insight written under it.

![Data model](images/model_mgh.png)

My original Power BI dashboard for this dataset:

![Original Power BI dashboard](images/original_dashboard.png)

## Insights

1. 409 inpatient stays began within 30 days of the same patient's previous discharge, among 29 patients. Five patients accounted for about half of them (50.9%).
2. Most of these returns cannot be explained yet: 81% have no admission reason recorded, and 22 of the 29 patients were 65 or older.
3. Most repeat activity was across different care settings. 854 patients (88%) had more than one encounter of any kind.
4. Encounters were steady at 2,228 to 2,519 a year from 2015 to 2020, with two single year spikes: 1,103 extra procedure visits in 2014 and 1,001 vaccination visits in 2021.
5. The patients are an older group: 57% were 65 or older at their last record, and 369 were 80 or older.
6. Recorded payer coverage was less than a third of claim cost: $31.1m of $101.5m (30.6%), leaving $70.4m without recorded payer coverage.
7. Uninsured care was the largest single block of cost: $49.3m, or 48.5% of claim cost, across 262 patients.
8. Coverage looks missing for commercial payers. Five payers show almost no coverage on $14.1m of claims, while Blue Cross Blue Shield covered 69.1%.
9. Cost sits with a few patients. The costliest 10% of patients account for 70.5% of claim cost, and the top ten alone for 30.6%.
10. Urgent care is expensive and poorly covered: 13% of encounters, 23% of claim cost and 13.1% covered.
11. One procedure dominates cost. Electrical cardioversion cost $35.8m, 34% of procedure cost.

![Brief page 2](images/brief_page2.png)

## Recommendations

These are proposals for the executive team to consider.

1. Review the five patients with the most returns first. Classify planned and unplanned returns, then report the unplanned rate using an agreed denominator.
2. Check how admission reasons are captured, and report the share of inpatient records with a completed reason field.
3. Start with urgent care on coverage. Check whether eligible uninsured patients are being connected to coverage, since uninsured urgent care accounted for $19.4m.
4. Reconcile the commercial claims. Check a sample against billing and payment records to tell missing payment data apart from claims with no payment.
5. Review the main cost drivers, and track recurring costly encounters separately from single episodes.

![Brief page 3](images/brief_page3.png)

## How I Checked the Numbers

I built the same star schema in DuckDB and wrote 15 SQL views, one for each question, using CTEs and window functions. I then wrote a Python script that recalculates all 86 reported figures from the raw files and compares them with the SQL results. All 86 matched before any number went into the brief.

To run it:

```bash
pip install duckdb pandas matplotlib playwright
cd python
python build_database.py      # builds the database, runs the quality checks, exports data/model/*.csv
python validate_findings.py   # checks 86 figures and stops on any mismatch
python make_charts.py
python draw_data_model.py
python build_brief.py
python render_brief.py
node build_pptx.js            # builds report/executive_brief.pptx
```

## Notes

An inpatient return is an inpatient stay that starts within 30 days of the same patient's previous inpatient discharge. 143 stays start before the previous stay ends, and I left these out of the count. I report the 409 returns as a count rather than a rate until the right denominator is agreed.

Repeat care means more than one encounter of any kind. My original dashboard labelled these 854 patients as readmitted. This version separates the two.

$70.4m is claim cost without recorded payer coverage. Patient payment and written off amounts would be needed to work out the final balance.

Five commercial payers (Humana, Aetna, UnitedHealthcare, Cigna and Anthem) record almost no coverage, which looks like a gap in the data rather than claims that were truly unpaid.

The data ends on 5 February 2022, so 2022 is left out of the yearly chart.

Most ambulatory, outpatient and urgent care visits last 15 minutes (median). The average is pulled up by a few long records.
