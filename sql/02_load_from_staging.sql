-- =====================================================================
-- 02  Load the star schema from staging tables (stg_encounters, stg_patients, stg_payers, stg_procedures)
-- =====================================================================
INSERT INTO dim_patient
WITH last_enc AS (SELECT PATIENT, MAX(CAST(start_ts AS DATE)) AS last_date FROM stg_encounters GROUP BY PATIENT),
     p AS (
        SELECT s.Id, s.GENDER, s.RACE, s.ETHNICITY, s.COUNTY, CAST(s.BIRTHDATE AS DATE) AS bd, CAST(s.DEATHDATE AS DATE) AS dd,
               CAST(FLOOR(date_diff('day', CAST(s.BIRTHDATE AS DATE), COALESCE(CAST(s.DEATHDATE AS DATE), l.last_date)) / 365.25) AS SMALLINT) AS age
        FROM stg_patients s JOIN last_enc l ON l.PATIENT = s.Id)
SELECT ROW_NUMBER() OVER (ORDER BY Id), Id,
       CASE GENDER WHEN 'M' THEN 'Male' ELSE 'Female' END, RACE, ETHNICITY, COUNTY, bd, dd, dd IS NOT NULL, age,
       CASE WHEN age < 35 THEN '18 to 34' WHEN age < 50 THEN '35 to 49' WHEN age < 65 THEN '50 to 64'
            WHEN age < 80 THEN '65 to 79' ELSE '80 plus' END
FROM p;

INSERT INTO dim_payer
SELECT ROW_NUMBER() OVER (ORDER BY NAME), Id, CASE WHEN NAME = 'NO_INSURANCE' THEN 'No insurance' ELSE NAME END,
       CASE WHEN NAME IN ('Medicare', 'Medicaid', 'Dual Eligible') THEN 'Government'
            WHEN NAME = 'NO_INSURANCE' THEN 'Uninsured' ELSE 'Commercial' END
FROM stg_payers;

INSERT INTO dim_date
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER), d, year(d), quarter(d), month(d), strftime(d, '%b')
FROM (SELECT CAST(r AS DATE) AS d FROM range(DATE '2011-01-01', DATE '2022-12-31', INTERVAL 1 DAY) t(r)) c;

INSERT INTO fact_encounter
SELECT ROW_NUMBER() OVER (ORDER BY e.start_ts, e.Id), e.Id, p.patient_key, y.payer_key,
       CAST(strftime(e.start_ts, '%Y%m%d') AS INTEGER),
       e.ENCOUNTERCLASS, e.DESCRIPTION, e.REASONDESCRIPTION, e.start_ts, e.stop_ts,
       ROUND(date_diff('second', e.start_ts, e.stop_ts) / 3600.0, 2),
       e.BASE_ENCOUNTER_COST, e.TOTAL_CLAIM_COST, e.PAYER_COVERAGE
FROM stg_encounters e
JOIN dim_patient p ON p.patient_id = e.PATIENT
JOIN dim_payer y   ON y.payer_id = e.PAYER;

INSERT INTO fact_procedure
SELECT ROW_NUMBER() OVER (ORDER BY s.start_ts, s.ENCOUNTER, s.CODE), f.encounter_key, f.patient_key,
       CAST(strftime(s.start_ts, '%Y%m%d') AS INTEGER), s.CODE, s.DESCRIPTION, s.BASE_COST
FROM stg_procedures s JOIN fact_encounter f ON f.encounter_id = s.ENCOUNTER;
