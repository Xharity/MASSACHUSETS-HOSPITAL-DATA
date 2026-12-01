# Power BI dashboard layout

Canvas 1280 × 720, theme `theme_mgh.json`. Light grey page, white boxes with a navy top bar (red for problem visuals). Each box: title with the finding, a one line description, the visual, then the insight in a shaded strip below it. Red marks problems only.

The layout keeps the KPI banner from my original dashboard (`images/original_dashboard.png`) and adds one tall visual beside a 2 × 2 grid.

## Page 1: Patients and care

| Zone | Position (x, y, w, h) | Visual | Content |
|---|---|---|---|
| Header | 0, 0, 1280, 110 | Text | Headline and summary |
| KPI banner | y 115, h 85, 6 cards in one strip | Cards | Patients, Encounters, Repeat Care Patients, Inpatient Stays, Inpatient Returns 30 Day (red), median inpatient stay |
| Left, tall | 10, 210, 420, 500 | Column | Encounters by year, 2011 to 2021; 2014 and 2021 highlighted |
| Grid top | y 210, h 245, w 415 each | Bar; column | Encounters by care setting with share; Inpatient Returns 30 Day for the ten patients with the most (top five red) |
| Grid bottom | y 465, h 245, w 415 each | Butterfly bar; bar | Patients by age band and gender; Encounters by recorded reason, top six |

## Page 2: Cost and coverage

| Zone | Position (x, y, w, h) | Visual | Content |
|---|---|---|---|
| Header | 0, 0, 1280, 110 | Text | Headline and summary |
| KPI banner | y 115, h 85, 6 cards | Cards | Claim Cost, Average Cost per Encounter, Coverage Rate (recorded coverage), Uncovered Cost labelled "Without recorded payer coverage" (red), Uninsured share of encounters (red), top 10% of patients share of cost |
| Left, tall | 10, 210, 420, 500 | Stacked bar | Claim Cost by payer, split into Payer Coverage and Uncovered Cost |
| Grid top | y 210, h 245, w 415 each | Clustered column; column | Share of Claim Cost and Coverage Rate by payer type; share of cost by patient decile (Patient Cost Rank) |
| Grid bottom | y 465, h 245, w 415 each | Clustered column; bar | Share of Encounters and Share of Claim Cost by care setting; Procedure Cost for the five costliest procedures |
| Slicers | collapsible right panel | Year, Payer type, Care setting, Gender |
