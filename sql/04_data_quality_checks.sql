-- =====================================================================
-- 04  Data quality checks. Blocking checks must return 0; flags stay visible in the report.
-- =====================================================================
SELECT 'Blocking' AS level, 'Encounter rows match staging' AS check_name,
       ABS((SELECT COUNT(*) FROM fact_encounter) - (SELECT COUNT(*) FROM stg_encounters)) AS failures
UNION ALL SELECT 'Blocking', 'Procedure rows match staging', ABS((SELECT COUNT(*) FROM fact_procedure) - (SELECT COUNT(*) FROM stg_procedures))
UNION ALL SELECT 'Blocking', 'Patients match staging', ABS((SELECT COUNT(*) FROM dim_patient) - (SELECT COUNT(*) FROM stg_patients))
UNION ALL SELECT 'Blocking', 'Claim cost reconciles to staging (dollars)',
       CAST(ABS((SELECT SUM(total_claim_cost) FROM fact_encounter) - (SELECT SUM(TOTAL_CLAIM_COST) FROM stg_encounters)) AS INTEGER)
UNION ALL SELECT 'Blocking', 'Payer coverage above claim cost', COUNT(*) FROM fact_encounter WHERE payer_coverage > total_claim_cost + 0.01
UNION ALL SELECT 'Blocking', 'Encounters that end before they start', COUNT(*) FROM fact_encounter WHERE stop_ts < start_ts
UNION ALL SELECT 'Flag', 'Inpatient stays that start before the previous stay ends',
       COUNT(*) FROM (SELECT start_ts < LAG(stop_ts) OVER (PARTITION BY patient_key ORDER BY start_ts) AS overlap
                      FROM fact_encounter WHERE encounter_class = 'inpatient') x WHERE overlap
UNION ALL SELECT 'Flag', 'Commercial payer encounters with no coverage recorded',
       COUNT(*) FROM fact_encounter f JOIN dim_payer p USING (payer_key) WHERE p.payer_type = 'Commercial' AND f.payer_coverage = 0
UNION ALL SELECT 'Flag', 'Encounters in 2022 (data ends 5 February)', COUNT(*) FROM fact_encounter WHERE year(start_ts) = 2022;
