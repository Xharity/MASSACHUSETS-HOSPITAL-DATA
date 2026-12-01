-- =====================================================================
-- 03  Analysis views: one per business question. Money in US dollars.
-- =====================================================================

-- Q1. Headline figures
CREATE OR REPLACE VIEW vw_headline AS
SELECT (SELECT COUNT(*) FROM dim_patient)                                    AS patients,
       COUNT(*)                                                              AS encounters,
       (SELECT COUNT(*) FROM fact_procedure)                                 AS procedures,
       SUM(total_claim_cost)                                                 AS claim_cost,
       ROUND(AVG(total_claim_cost), 2)                                       AS avg_cost_per_encounter,
       SUM(payer_coverage)                                                   AS payer_coverage,
       ROUND(SUM(payer_coverage) / SUM(total_claim_cost), 4)                 AS coverage_rate,
       SUM(total_claim_cost) - SUM(payer_coverage)                           AS uncovered_cost,
       (SELECT COUNT(*) FROM (SELECT patient_key FROM fact_encounter GROUP BY 1 HAVING COUNT(*) > 1) x) AS returning_patients,
       (SELECT COUNT(*) FROM dim_patient WHERE is_deceased)                  AS deceased_patients
FROM fact_encounter;

-- Q2. Encounters and cost by year (2022 holds only 2 to 5 weeks of data)
CREATE OR REPLACE VIEW vw_yearly AS
SELECT d.year_no,
       COUNT(*)                                                              AS encounters,
       COUNT(DISTINCT f.patient_key)                                         AS patients_seen,
       SUM(f.total_claim_cost)                                               AS claim_cost,
       ROUND(AVG(f.total_claim_cost), 2)                                     AS avg_cost,
       ROUND(SUM(f.payer_coverage) / SUM(f.total_claim_cost), 4)             AS coverage_rate,
       COUNT(*) FILTER (WHERE f.encounter_type LIKE 'Patient encounter procedure%')          AS patient_encounter_procedures,
       COUNT(*) FILTER (WHERE f.encounter_type LIKE 'Administration of vaccine%')            AS vaccine_encounters
FROM fact_encounter f JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.year_no;

-- Q3. Encounter classes: volume, cost, coverage and time in hospital
CREATE OR REPLACE VIEW vw_class AS
SELECT encounter_class,
       COUNT(*)                                                              AS encounters,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)                      AS share_of_encounters,
       SUM(total_claim_cost)                                                 AS claim_cost,
       ROUND(SUM(total_claim_cost) / SUM(SUM(total_claim_cost)) OVER (), 4)  AS share_of_cost,
       ROUND(AVG(total_claim_cost), 2)                                       AS avg_cost,
       ROUND(SUM(payer_coverage) / SUM(total_claim_cost), 4)                 AS coverage_rate,
       ROUND(AVG(duration_hours), 1)                                         AS avg_hours,
       ROUND(MEDIAN(duration_hours), 2)                                      AS median_hours
FROM fact_encounter
GROUP BY encounter_class;

-- Q4. Inpatient readmissions within 30 days of the previous inpatient discharge.
--     Stays that start before the previous stay has ended (overlapping records) are not counted as readmissions.
CREATE OR REPLACE VIEW vw_inpatient_stay AS
SELECT f.encounter_key, f.patient_key, f.start_ts, f.stop_ts, f.reason, f.duration_hours, f.total_claim_cost,
       LAG(f.stop_ts) OVER (PARTITION BY f.patient_key ORDER BY f.start_ts)                                    AS prev_discharge,
       date_diff('second', LAG(f.stop_ts) OVER (PARTITION BY f.patient_key ORDER BY f.start_ts), f.start_ts) / 86400.0 AS days_since_discharge
FROM fact_encounter f WHERE f.encounter_class = 'inpatient';

CREATE OR REPLACE VIEW vw_readmission AS
SELECT COUNT(*)                                                              AS inpatient_stays,
       COUNT(DISTINCT patient_key)                                           AS inpatient_patients,
       COUNT(*) FILTER (WHERE days_since_discharge BETWEEN 0 AND 30)         AS readmissions_30d,
       ROUND(COUNT(*) FILTER (WHERE days_since_discharge BETWEEN 0 AND 30) * 1.0 / COUNT(*), 4) AS readmission_rate,
       COUNT(DISTINCT patient_key) FILTER (WHERE days_since_discharge BETWEEN 0 AND 30)        AS readmitted_patients,
       COUNT(*) FILTER (WHERE days_since_discharge < 0)                      AS overlapping_stays,
       ROUND(AVG(duration_hours), 1)                                         AS avg_stay_hours,
       ROUND(MEDIAN(duration_hours), 1)                                      AS median_stay_hours
FROM vw_inpatient_stay;

CREATE OR REPLACE VIEW vw_readmission_reason AS
SELECT COALESCE(reason, 'No reason recorded')                                AS reason,
       COUNT(*)                                                              AS readmissions,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)                      AS share
FROM vw_inpatient_stay WHERE days_since_discharge BETWEEN 0 AND 30
GROUP BY 1;

CREATE OR REPLACE VIEW vw_readmission_patient AS
SELECT patient_key, COUNT(*) AS readmissions,
       RANK() OVER (ORDER BY COUNT(*) DESC, patient_key)                     AS patient_rank
FROM vw_inpatient_stay WHERE days_since_discharge BETWEEN 0 AND 30
GROUP BY patient_key;

-- Q5. Payers: who pays, and how much of the claim is covered
CREATE OR REPLACE VIEW vw_payer AS
SELECT p.payer_name, p.payer_type,
       COUNT(*)                                                              AS encounters,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)                      AS share_of_encounters,
       SUM(f.total_claim_cost)                                               AS claim_cost,
       ROUND(SUM(f.total_claim_cost) / SUM(SUM(f.total_claim_cost)) OVER (), 4) AS share_of_cost,
       SUM(f.payer_coverage)                                                 AS covered,
       SUM(f.total_claim_cost) - SUM(f.payer_coverage)                       AS uncovered,
       ROUND(SUM(f.payer_coverage) / SUM(f.total_claim_cost), 4)             AS coverage_rate,
       COUNT(DISTINCT f.patient_key)                                         AS patients
FROM fact_encounter f JOIN dim_payer p ON p.payer_key = f.payer_key
GROUP BY p.payer_name, p.payer_type;

CREATE OR REPLACE VIEW vw_payer_type AS
SELECT payer_type, SUM(encounters) AS encounters, SUM(claim_cost) AS claim_cost, SUM(covered) AS covered,
       ROUND(SUM(covered) / SUM(claim_cost), 4) AS coverage_rate,
       ROUND(SUM(claim_cost) / (SELECT SUM(total_claim_cost) FROM fact_encounter), 4) AS share_of_cost
FROM vw_payer GROUP BY payer_type;

-- Q6. Cost concentration: share of claim cost by patient decile
CREATE OR REPLACE VIEW vw_patient_cost AS
SELECT patient_key, COUNT(*) AS encounters, SUM(total_claim_cost) AS claim_cost,
       NTILE(10) OVER (ORDER BY SUM(total_claim_cost) DESC, patient_key) AS cost_decile,
       ROW_NUMBER() OVER (ORDER BY SUM(total_claim_cost) DESC, patient_key) AS cost_rank
FROM fact_encounter GROUP BY patient_key;

CREATE OR REPLACE VIEW vw_cost_decile AS
SELECT cost_decile, COUNT(*) AS patients, SUM(claim_cost) AS claim_cost,
       ROUND(SUM(claim_cost) / SUM(SUM(claim_cost)) OVER (), 4)              AS share_of_cost
FROM vw_patient_cost GROUP BY cost_decile;

-- Q7. Encounter types by cost
CREATE OR REPLACE VIEW vw_encounter_type AS
SELECT encounter_type, encounter_class,
       COUNT(*)                                                              AS encounters,
       SUM(total_claim_cost)                                                 AS claim_cost,
       ROUND(AVG(total_claim_cost), 2)                                       AS avg_cost,
       ROUND(SUM(total_claim_cost) / SUM(SUM(total_claim_cost)) OVER (), 4)  AS share_of_cost,
       RANK() OVER (ORDER BY SUM(total_claim_cost) DESC)                     AS cost_rank
FROM fact_encounter GROUP BY encounter_type, encounter_class;

-- Q8. Reasons for encounters (where a condition was recorded)
CREATE OR REPLACE VIEW vw_reason AS
SELECT reason, COUNT(*) AS encounters, SUM(total_claim_cost) AS claim_cost,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS reason_rank
FROM fact_encounter WHERE reason IS NOT NULL GROUP BY reason;

-- Q9. Patients by age and gender
CREATE OR REPLACE VIEW vw_age_gender AS
SELECT age_band, gender, COUNT(*) AS patients FROM dim_patient GROUP BY age_band, gender;

-- Q10. Procedures by cost
CREATE OR REPLACE VIEW vw_procedure AS
SELECT procedure_name, COUNT(*) AS procedures, SUM(base_cost) AS cost, ROUND(AVG(base_cost), 2) AS avg_cost,
       ROUND(SUM(base_cost) / SUM(SUM(base_cost)) OVER (), 4) AS share_of_cost,
       RANK() OVER (ORDER BY SUM(base_cost) DESC) AS cost_rank
FROM fact_procedure GROUP BY procedure_name;
